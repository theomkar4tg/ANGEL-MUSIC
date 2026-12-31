import asyncio
import os
import re

from AngelxMusic import YouTube, nand
from AngelxMusic.misc import db
from AngelxMusic.core.mediacheck import is_remote
from AngelxMusic.platforms.Youtube import _extract_id, get_autoplay, is_external_path
from AngelxMusic.utils.database import get_lang, is_autoplay
from AngelxMusic.utils.formatters import seconds_to_min, time_to_seconds
from AngelxMusic.utils.logger import autoplay_logs
from AngelxMusic.utils.rich_stream import send_now_playing_rich
from AngelxMusic.utils.stream.history import (
    norm_title,
    record_played,
    record_title,
    was_recently_played,
    was_title_played,
)
from AngelxMusic.utils.stream.queue import put_queue
from AngelxMusic.utils.stream.seed import get_seed
from AngelxMusic.utils.thumbnails import get_thumb
from strings import get_string

PREFETCH_AFTER = 5
DOWNLOAD_TIMEOUT = 90
FALLBACK_TIMEOUT = 40
READY_WAIT = 45
API_TIMEOUT = 25
API_RETRIES = 3

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_cache = {}


def _new_entry(source_id, carry=None, video=False, failed=None, title=None):
    return {
        "source_id": source_id,
        "title": title,
        "video": video,
        "tracks": [],
        "carry": carry or [],
        "failed": set(failed or ()),
        "ready": None,
        "inflight": None,
        "task": None,
    }


def _track_id(track):
    if not isinstance(track, dict):
        return None
    raw = track.get("video_id") or track.get("id") or track.get("url")
    return _extract_id(raw)


def _format_duration(raw):
    if raw is None or raw == "":
        return "00:00"
    if isinstance(raw, (int, float)):
        return seconds_to_min(int(raw)) if raw > 0 else "00:00"
    text = str(raw).strip()
    if ":" in text:
        try:
            sec = time_to_seconds(text)
            return seconds_to_min(sec) if sec > 0 else "00:00"
        except ValueError:
            return "00:00"
    try:
        sec = int(float(text))
        return seconds_to_min(sec) if sec > 0 else "00:00"
    except ValueError:
        return "00:00"


def _source_ready(path):
    return bool(path) and (is_remote(path) or os.path.exists(path))


def _in_any_queue(path):
    for queue in db.values():
        for item in queue or []:
            if item.get("file") == path:
                return True
    return False


def _release_file(path):
    if not path or is_remote(path) or is_external_path(path) or _in_any_queue(path):
        return
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


def _discard_entry(entry):
    picked = entry.get("ready")
    entry["ready"] = None
    if picked:
        _release_file(picked[3])


def discard_prefetch(chat_id):
    entry = _cache.pop(chat_id, None)
    if entry:
        _discard_entry(entry)


def _clean(chat_id, entry, tracks):
    out = []
    seen = {entry["source_id"]} | entry["failed"]
    for track in tracks or []:
        video_id = _track_id(track)
        if not video_id or video_id in seen or was_recently_played(chat_id, video_id):
            continue
        t_title = track.get("title")
        if was_title_played(chat_id, t_title):
            continue
        if entry.get("title") and norm_title(t_title) == norm_title(entry["title"]):
            continue
        seen.add(video_id)
        normalized = dict(track)
        normalized["video_id"] = video_id
        out.append(normalized)
    return out


async def _download(next_id, video, timeout):
    task = asyncio.ensure_future(
        YouTube.download(next_id, None, video=video, videoid=True)
    )
    try:
        return await asyncio.wait_for(asyncio.shield(task), timeout)
    except Exception:
        return None, False


async def _pick(chat_id, entry, video, timeout):
    while _cache.get(chat_id) is entry and entry["tracks"]:
        track = entry["tracks"].pop(0)
        next_id = _track_id(track)
        if not next_id or was_recently_played(chat_id, next_id):
            continue
        entry["inflight"] = next_id
        thumb = asyncio.ensure_future(get_thumb(next_id))
        file_path, direct = await _download(next_id, video, timeout)
        entry["inflight"] = None
        if not _source_ready(file_path):
            entry["failed"].add(next_id)
            if not thumb.done():
                thumb.cancel()
            continue
        title = (track.get("title") or "Autoplay Track").title()
        duration_min = _format_duration(track.get("duration"))
        try:
            img = await thumb
        except Exception:
            img = None
        return next_id, title, duration_min, file_path, direct, img
    return None


async def _fetch_tracks(chat_id, entry):
    try:
        fresh = await get_autoplay(
            entry["source_id"],
            timeout=API_TIMEOUT,
            retries=API_RETRIES,
            seed_id=get_seed(chat_id),
            title=entry.get("title"),
        )
    except Exception:
        fresh = []
    tracks = _clean(chat_id, entry, fresh)
    if not tracks:
        tracks = _clean(chat_id, entry, entry["carry"])
    entry["tracks"] = tracks


async def _prefetch(chat_id, entry):
    try:
        await _fetch_tracks(chat_id, entry)
        if _cache.get(chat_id) is not entry:
            return
        picked = await _pick(chat_id, entry, entry["video"], DOWNLOAD_TIMEOUT)
    except Exception:
        picked = None
    if picked and _cache.get(chat_id) is not entry:
        _release_file(picked[3])
        picked = None
    entry["ready"] = picked


def _is_youtube_id(value):
    return bool(value) and bool(_ID_RE.match(str(value)))


async def schedule_prefetch(chat_id, playing):
    if not playing or len(playing) != 1:
        return
    item = playing[0]
    if item.get("played", 0) < PREFETCH_AFTER:
        return
    source_id = item.get("vidid")
    if not _is_youtube_id(source_id):
        return
    queued = str(item.get("file"))
    if queued.startswith("live_") or queued == "index_url":
        return
    entry = _cache.get(chat_id)
    if entry and entry["source_id"] == source_id:
        return
    if not await is_autoplay(chat_id):
        return
    carry = list(entry["tracks"]) if entry else []
    if entry:
        _discard_entry(entry)
    video = str(item.get("streamtype")) == "video"
    fresh = _new_entry(source_id, carry, video, title=item.get("title"))
    _cache[chat_id] = fresh
    fresh["task"] = asyncio.ensure_future(_prefetch(chat_id, fresh))


async def try_autoplay(chat_id, popped) -> bool:
    if not popped:
        return False

    if not await is_autoplay(chat_id):
        return False

    raw_source_id = popped.get("vidid")
    if not raw_source_id or raw_source_id in ("telegram", "soundcloud"):
        return False
    source_id = _extract_id(raw_source_id)
    if not source_id:
        return False

    original_chat_id = popped.get("chat_id") or chat_id
    video = str(popped.get("streamtype")) == "video"

    entry = _cache.get(chat_id)
    picked = None
    leftover = []
    failed = set()

    if entry and entry["source_id"] == source_id:
        task = entry.get("task")
        if task is not None and not task.done():
            try:
                await asyncio.wait_for(asyncio.shield(task), READY_WAIT)
            except Exception:
                pass
        picked = entry.get("ready")
        entry["ready"] = None
        if picked and not _source_ready(picked[3]):
            picked = None
        leftover = list(entry["tracks"])
        failed = set(entry["failed"])
        if entry.get("inflight"):
            failed.add(entry["inflight"])
    elif entry:
        _discard_entry(entry)
        leftover = list(entry["tracks"])

    if not picked:
        same_source = bool(entry) and entry["source_id"] == source_id
        entry = _new_entry(source_id, leftover, video, failed, title=popped.get("title"))
        _cache[chat_id] = entry
        if same_source:
            entry["tracks"] = _clean(chat_id, entry, leftover)
        if not entry["tracks"]:
            await _fetch_tracks(chat_id, entry)
        picked = await _pick(chat_id, entry, video, FALLBACK_TIMEOUT)

    if not picked:
        return False

    next_id, title, duration_min, file_path, direct, img = picked

    from AngelxMusic.core.call import Angel

    try:
        await Angel.skip_stream(chat_id, file_path, video=video)
    except Exception:
        _release_file(file_path)
        return False

    record_played(chat_id, next_id)
    record_title(chat_id, title)
    record_title(chat_id, popped.get("title"))

    db.setdefault(chat_id, [])
    await put_queue(
        chat_id,
        original_chat_id,
        file_path if direct else f"vid_{next_id}",
        title,
        duration_min,
        "Autoplay",
        next_id,
        nand.id,
        "video" if video else "audio",
    )

    try:
        language = await get_lang(original_chat_id)
        _ = get_string(language)

        run = await send_now_playing_rich(
            nand,
            chat_id,
            original_chat_id,
            img,
            _["stream_1"].format(
                f"https://t.me/{nand.username}?start=info_{next_id}",
                title,
                duration_min,
                "Autoplay",
            ),
        )
        if db.get(chat_id):
            db[chat_id][0]["mystic"] = run
            db[chat_id][0]["markup"] = "stream"
    except Exception:
        pass
    try:
        await autoplay_logs(
            original_chat_id,
            title,
            next_id,
            popped.get("title"),
            video,
        )
    except Exception:
        pass
    return True

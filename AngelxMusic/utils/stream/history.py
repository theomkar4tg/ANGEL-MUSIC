MAX_HISTORY = 30

_history = {}


def record_played(chat_id, video_id):
    if not video_id:
        return
    played = _history.setdefault(chat_id, [])
    if video_id in played:
        played.remove(video_id)
    played.append(video_id)
    if len(played) > MAX_HISTORY:
        del played[: len(played) - MAX_HISTORY]


def was_recently_played(chat_id, video_id) -> bool:
    return video_id in _history.get(chat_id, [])


import re as _re

_titles = {}
_JUNK = _re.compile(r"official|video|lyrics?|lyrical|audio|full song|hd|4k|visualizer|music|song|feat\.?|ft\.?")


def norm_title(title):
    text = _re.sub(r"[\(\[].*?[\)\]]", " ", str(title or "").lower())
    text = _JUNK.sub(" ", text)
    return _re.sub(r"[^a-z0-9\u0900-\u097f]+", "", text)


def record_title(chat_id, title):
    key = norm_title(title)
    if not key:
        return
    seen = _titles.setdefault(chat_id, [])
    if key in seen:
        seen.remove(key)
    seen.append(key)
    if len(seen) > MAX_HISTORY:
        del seen[: len(seen) - MAX_HISTORY]


def was_title_played(chat_id, title) -> bool:
    key = norm_title(title)
    return bool(key) and key in _titles.get(chat_id, [])

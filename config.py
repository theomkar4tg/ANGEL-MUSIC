import re
from os import getenv

from dotenv import load_dotenv
from pyrogram import filters

load_dotenv()

                              
API_ID = int(getenv("API_ID", ""))
API_HASH = getenv("API_HASH", "")

                     
BOT_TOKEN = getenv("BOT_TOKEN", "")

                        
MONGO_DB_URI = getenv("MONGO_DB_URI", "")

DURATION_LIMIT_MIN = int(getenv("DURATION_LIMIT", "60"))

LOGGER_ID = int(getenv("LOGGER_ID", "0"))
OWNER_ID = int(getenv("OWNER_ID", "7574330905"))

                 
HEROKU_APP_NAME = getenv("HEROKU_APP_NAME", "")

                                       
HEROKU_API_KEY = getenv("HEROKU_API_KEY", "")

UPSTREAM_REPO = getenv(
    "UPSTREAM_REPO",
    "https://github.com/theomkar4tg/ANGEL-MUSIC",
)

UPSTREAM_BRANCH = getenv("UPSTREAM_BRANCH", "main")

GIT_TOKEN = getenv("GIT_TOKEN")

# Get API Key from @SHRUTIAPIBOT

SUPPORT_CHANNEL = getenv(
    "SUPPORT_CHANNEL",
    "https://t.me/DWARKA_NAGARI"
)

SUPPORT_CHAT = getenv(
    "SUPPORT_CHAT",
    "https://t.me/DWARKA_NAGARI"
)

AUTO_LEAVING_ASSISTANT = getenv(
    "AUTO_LEAVING_ASSISTANT",
    "False"
).lower() == "true"

                                          
SPOTIFY_CLIENT_ID = getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = getenv("SPOTIFY_CLIENT_SECRET")

PLAYLIST_FETCH_LIMIT = int(
    getenv("PLAYLIST_FETCH_LIMIT", "25")
)

TG_AUDIO_FILESIZE_LIMIT = int(
    getenv("TG_AUDIO_FILESIZE_LIMIT", "104857600")
)

TG_VIDEO_FILESIZE_LIMIT = int(
    getenv("TG_VIDEO_FILESIZE_LIMIT", "1073741824")
)

                        
STRING1 = getenv("STRING_SESSION")
STRING2 = getenv("STRING_SESSION2")
STRING3 = getenv("STRING_SESSION3")
STRING4 = getenv("STRING_SESSION4")
STRING5 = getenv("STRING_SESSION5")

BANNED_USERS = filters.user()
adminlist = {}
lyrical = {}
votemode = {}
autoclean = []
confirmer = {}

START_IMG_URL = getenv(
    "START_IMG_URL",
    "https://files.catbox.moe/9ny0gf.jpg"
)

PING_IMG_URL = getenv(
    "PING_IMG_URL",
    "https://files.catbox.moe/9ny0gf.jpg"
)

PLAYLIST_IMG_URL = "https://files.catbox.moe/9ny0gf.jpg"
STATS_IMG_URL = "https://files.catbox.moe/9ny0gf.jpg"
TELEGRAM_AUDIO_URL = "https://files.catbox.moe/9ny0gf.jpg"
TELEGRAM_VIDEO_URL = "https://files.catbox.moe/9ny0gf.jpg"
STREAM_IMG_URL = "https://files.catbox.moe/9ny0gf.jpg"
SOUNCLOUD_IMG_URL = "https://files.catbox.moe/9ny0gf.jpg"
YOUTUBE_IMG_URL = "https://files.catbox.moe/9ny0gf.jpg"
SPOTIFY_ARTIST_IMG_URL = "https://files.catbox.moe/9ny0gf.jpg"
SPOTIFY_ALBUM_IMG_URL = "https://files.catbox.moe/9ny0gf.jpg"
SPOTIFY_PLAYLIST_IMG_URL = "https://files.catbox.moe/9ny0gf.jpg"


def time_to_seconds(time):
    stringt = str(time)
    return sum(
        int(x) * 60 ** i
        for i, x in enumerate(reversed(stringt.split(":")))
    )


DURATION_LIMIT = int(
    time_to_seconds(f"{DURATION_LIMIT_MIN}:00")
)


if SUPPORT_CHANNEL:
    if not re.match("(?:http|https)://", SUPPORT_CHANNEL):
        raise SystemExit(
            "[ERROR] SUPPORT_CHANNEL url must start with https://"
        )

if SUPPORT_CHAT:
    if not re.match("(?:http|https)://", SUPPORT_CHAT):
        raise SystemExit(
            "[ERROR] SUPPORT_CHAT url must start with https://"
        )

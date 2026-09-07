from pathlib import Path


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RINGTONES_DIR = PROJECT_ROOT / "downloads" / "ringtones"
METADATA_DIR = PROJECT_ROOT / "metadata" / "ringtones"
TEMP_DIR = PROJECT_ROOT / "temp" / "ringtones"


# ============================================================
# RINGTONE SETTINGS
# ============================================================

# Maximum length of the final ringtone.
MAX_DURATION_SECONDS = 30

# All final ringtones will be MP3.
OUTPUT_EXTENSION = ".mp3"

# Good balance between quality and file size.
MP3_BITRATE = "128k"


# ============================================================
# DELAY / NETWORK SETTINGS
# ============================================================

# Delay between downloads so we don't hammer Wikimedia.
DOWNLOAD_DELAY_SECONDS = 5

# HTTP request timeout.
REQUEST_TIMEOUT = 60

# Download chunks.
CHUNK_SIZE = 1024 * 256

# Number of Wikimedia results per API request.
WIKIMEDIA_PAGE_SIZE = 50


# ============================================================
# WIKIMEDIA COMMONS
# ============================================================

WIKIMEDIA_API_URL = (
    "https://commons.wikimedia.org/w/api.php"
)

USER_AGENT = (
    "EmaanWallpaperManager/1.0 "
    "(Islamic ringtone downloader)"
)


# ============================================================
# SEARCH TERMS
# ============================================================

CATEGORY_SEARCH_TERMS = {

    "adhan": [
        "Adhan",
        "Azan",
        "Athan",
        "Call to prayer",
        "Muslim call to prayer",
        "Islamic call to prayer",
    ],

    "nasheed": [
        "Nasheed",
        "Islamic nasheed",
        "Nasheed vocal",
        "Islamic chant",
    ],

    "quran": [
        "Quran recitation",
        "Quran tilawat",
        "Koran recitation",
        "Quran audio",
    ],

    "dua": [
        "Dua",
        "Islamic dua",
        "Muslim supplication",
        "Islamic prayer",
    ],

    "dhikr": [
        "Dhikr",
        "Zikr",
        "Islamic dhikr",
        "Islamic zikr",
        "Tasbih",
    ],

    "islamic": [
        "Islamic audio",
        "Islamic recitation",
        "Islamic prayer",
        "Islamic vocal",
    ],
}


# ============================================================
# AUDIO FORMATS
# ============================================================

ALLOWED_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".ogg",
    ".oga",
    ".flac",
    ".m4a",
    ".aac",
    ".opus",
}


# ============================================================
# LICENSES
# ============================================================

# Candidate licenses that may permit redistribution.
#
# The exact license for each file must still be checked before
# publishing/distributing the ringtone.

ALLOWED_LICENSE_KEYWORDS = [
    "CC0",
    "CC BY",
    "CC BY-SA",
    "Public domain",
    "Public Domain",
    "Free Art License",
]
"""
Configuration file for the Emaan Wallpapers Downloader
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ==================================================
# Load Environment Variables
# ==================================================
load_dotenv()

# ==================================================
# API Configuration
# ==================================================
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
PEXELS_API_URL = "https://api.pexels.com/v1/search"

# ==================================================
# Download Configuration
# ==================================================

# Folder name
CATEGORY = "kaaba"

SEARCH_QUERIES = [
    "Kaaba",
    "Kaaba Mecca",
    "Masjid al Haram",
    "Holy Kaaba",
    "Makkah"
]

TARGET_IMAGES = 200

# Maximum allowed by Pexels API
IMAGES_PER_PAGE = 80

# ==================================================
# Wallpaper Quality Filters
# ==================================================

# Portrait wallpapers only

MIN_WIDTH = 1080
MIN_HEIGHT = 1920

# Height / Width
MIN_ASPECT_RATIO = 1.70
MAX_ASPECT_RATIO = 2.30

# ==================================================
# Project Paths
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DOWNLOAD_FOLDER = PROJECT_ROOT / "downloads" / CATEGORY
DOWNLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

METADATA_FOLDER = PROJECT_ROOT / "metadata"
METADATA_FOLDER.mkdir(parents=True, exist_ok=True)

# ==================================================
# Network
# ==================================================

REQUEST_TIMEOUT = 30
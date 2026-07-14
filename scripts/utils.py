"""
Utility functions for the Emaan Wallpapers Downloader.
"""

from pathlib import Path
import re


def ensure_directory(path: Path):
    """
    Create directory if it doesn't exist.
    """
    path.mkdir(parents=True, exist_ok=True)


def generate_filename(category: str, number: int) -> str:
    """
    Example:
        kaaba_001.jpg
        madinah_057.jpg
    """
    return f"{category}_{number:03d}.jpg"


def file_exists(path: Path) -> bool:
    """
    Check if a file already exists.
    """
    return path.exists()


def get_next_image_number(folder: Path, category: str) -> int:
    """
    Finds the next available image number.

    Example:

    kaaba_001.jpg
    kaaba_002.jpg
    kaaba_025.jpg

    Returns:
        26
    """

    ensure_directory(folder)

    pattern = re.compile(rf"{category}_(\d+)\.jpg")

    numbers = []

    for file in folder.glob("*.jpg"):
        match = pattern.match(file.name)
        if match:
            numbers.append(int(match.group(1)))

    if not numbers:
        return 1

    return max(numbers) + 1
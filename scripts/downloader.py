"""
Downloads wallpapers from Pexels.
"""

import requests
from tqdm import tqdm

from config import (
    CATEGORY,
    DOWNLOAD_FOLDER,
    SEARCH_QUERIES,
    TARGET_IMAGES,
    REQUEST_TIMEOUT,
    MIN_WIDTH,
    MIN_HEIGHT,
    MIN_ASPECT_RATIO,
    MAX_ASPECT_RATIO,
)

from pexels_client import PexelsClient

from utils import (
    ensure_directory,
    generate_filename,
    get_next_image_number,
)


class WallpaperDownloader:

    def __init__(self):

        self.client = PexelsClient()

        ensure_directory(DOWNLOAD_FOLDER)

        self.downloaded_ids = set()

        self.next_number = get_next_image_number(
            DOWNLOAD_FOLDER,
            CATEGORY
        )

    def is_valid_wallpaper(self, photo):

        width = photo["width"]
        height = photo["height"]

        # Portrait only
        if height <= width:
            return False

        # Minimum resolution
        if width < MIN_WIDTH:
            return False

        if height < MIN_HEIGHT:
            return False

        # Aspect ratio
        ratio = height / width

        if ratio < MIN_ASPECT_RATIO:
            return False

        if ratio > MAX_ASPECT_RATIO:
            return False

        return True

    def download(self):

        downloaded = 0

        print("\n" + "=" * 60)
        print(f"Category : {CATEGORY}")
        print(f"Target   : {TARGET_IMAGES}")
        print("=" * 60)

        for query in SEARCH_QUERIES:

            print(f"\nSearching: {query}")

            page = 1

            while downloaded < TARGET_IMAGES:

                photos = self.client.search_wallpapers(query, page)

                if not photos:
                    print("No more results.")
                    break

                print(f"\nPage {page} | {len(photos)} photos")

                for photo in tqdm(photos):
                    photo_id = photo["id"]

                    # Skip duplicate photos in current run
                    if photo_id in self.downloaded_ids:
                        continue

                    # Wallpaper quality filter
                    if not self.is_valid_wallpaper(photo):
                        continue

                    self.downloaded_ids.add(photo_id)

                    image_url = photo["src"]["large2x"]

                    filename = generate_filename(
                        CATEGORY,
                        self.next_number
                    )

                    file_path = DOWNLOAD_FOLDER / filename

                    try:

                        response = requests.get(
                            image_url,
                            timeout=REQUEST_TIMEOUT
                        )

                        response.raise_for_status()

                        with open(file_path, "wb") as file:
                            file.write(response.content)

                        print(f"✅ {filename}")

                        downloaded += 1
                        self.next_number += 1

                        if downloaded >= TARGET_IMAGES:
                            break

                    except Exception as e:

                        print(f"❌ Failed: {e}")

                page += 1

            print(f"Finished query: {query}")

            if downloaded >= TARGET_IMAGES:
                break

        print("\n" + "=" * 60)
        print("🎉 Download Completed")
        print("=" * 60)
        print(f"Category   : {CATEGORY}")
        print(f"Downloaded : {downloaded}")
        print(f"Folder     : {DOWNLOAD_FOLDER}")
        print("=" * 60)                    
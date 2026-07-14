"""
Pexels API Client
Responsible for communicating with the Pexels API.
"""

import requests

from config import (
    PEXELS_API_KEY,
    PEXELS_API_URL,
    IMAGES_PER_PAGE,
    REQUEST_TIMEOUT,
)


class PexelsClient:

    def __init__(self):
        self.headers = {
            "Authorization": PEXELS_API_KEY
        }

    def search_wallpapers(self, query: str, page: int):
        """
        Search wallpapers from Pexels.

        Args:
            query (str): Search keyword.
            page (int): Page number.

        Returns:
            list: List of photos.
        """

        params = {
            "query": query,
            "per_page": IMAGES_PER_PAGE,
            "page": page,
        }

        response = requests.get(
            PEXELS_API_URL,
            headers=self.headers,
            params=params,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        data = response.json()

        return data.get("photos", [])
print("🚀 main.py started")

from downloader import WallpaperDownloader


def main():
    downloader = WallpaperDownloader()
    downloader.download()


if __name__ == "__main__":
    main()
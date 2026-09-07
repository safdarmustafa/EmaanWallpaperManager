import argparse
import hashlib
import json
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote, unquote

import requests
from tqdm import tqdm

from ringtone_config import (
    CHUNK_SIZE,
    MAX_DURATION_SECONDS,
    METADATA_DIR,
    MP3_BITRATE,
    OUTPUT_EXTENSION,
    REQUEST_TIMEOUT,
    RINGTONES_DIR,
    TEMP_DIR,
)


# ============================================================
# INTERNET ARCHIVE
# ============================================================

IA_ADVANCED_SEARCH_URL = (
    "https://archive.org/advancedsearch.php"
)

IA_METADATA_URL = (
    "https://archive.org/metadata/"
)

IA_DOWNLOAD_URL = (
    "https://archive.org/download/"
)

USER_AGENT = (
    "EmaanWallpaperManager/1.0 "
    "(Islamic ringtone downloader)"
)

HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "*/*",
}


# ============================================================
# DOWNLOAD SETTINGS
# ============================================================

# Do not allow one source file to consume the whole run.
DOWNLOAD_TIMEOUT_SECONDS = 45

# Maximum source file size we are willing to download.
# We only need the first 30 seconds, so huge files are not useful.
MAX_SOURCE_SIZE_MB = 100

MAX_SOURCE_SIZE_BYTES = (
    MAX_SOURCE_SIZE_MB * 1024 * 1024
)

# Number of archive candidates requested per search.
SEARCH_ROWS = 100

# Maximum number of archive items to inspect.
# This prevents unnecessarily huge searches.
MAX_ITEMS_TO_INSPECT = 350

# Small pause between metadata requests.
METADATA_DELAY_SECONDS = 0.15

# Small pause between downloads.
DOWNLOAD_DELAY_SECONDS = 1


# ============================================================
# CATEGORY SEARCH TERMS
# ============================================================

CATEGORY_SEARCH_TERMS = {

    "adhan": [
        'title:"adhan"',
        'title:"azan"',
        'title:"athaan"',
        'title:"call to prayer"',
    ],

    "nasheed": [
        'title:"nasheed"',
        'title:"nasheeds"',
        'description:"nasheed"',
        'subject:"nasheed"',
        'title:"islamic song"',
        'title:"islamic chant"',
    ],

    "quran": [
        'title:"quran recitation"',
        'title:"quran"',
        'description:"quran recitation"',
    ],

    "dua": [
        'title:"dua"',
        'title:"duas"',
        'description:"islamic dua"',
    ],

    "dhikr": [
        'title:"dhikr"',
        'title:"zikr"',
        'description:"dhikr"',
    ],

    "islamic": [
        'title:"islamic"',
        'description:"islamic audio"',
        'subject:"islamic"',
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
# TEXT HELPERS
# ============================================================

def clean_text(value):

    if not value:
        return ""

    value = str(value)

    value = re.sub(
        r"<[^>]+>",
        " ",
        value,
    )

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


def sanitize_filename(name):

    name = unquote(
        str(name)
    )

    name = re.sub(
        r"\s+",
        "_",
        name,
    )

    name = re.sub(
        r"[^\w\-]",
        "",
        name,
        flags=re.UNICODE,
    )

    name = re.sub(
        r"_+",
        "_",
        name,
    )

    name = name.strip("_-")

    name = name[:100]

    if not name:
        name = "nasheed"

    return name


def make_source_hash(value):

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()[:12]


# ============================================================
# FILE HELPERS
# ============================================================

def get_extension(filename):

    suffix = Path(
        unquote(filename)
    ).suffix.lower()

    if suffix in ALLOWED_EXTENSIONS:
        return suffix

    return None


def count_existing_ringtones(category):

    category_dir = (
        RINGTONES_DIR
        / category
    )

    if not category_dir.exists():
        return 0

    files = list(
        category_dir.glob(
            f"*{OUTPUT_EXTENSION}"
        )
    )

    valid_count = 0

    for file_path in files:

        try:

            duration = get_duration(
                file_path
            )

            if duration <= (
                MAX_DURATION_SECONDS + 0.5
            ):
                valid_count += 1

        except Exception:
            pass

    return valid_count


# ============================================================
# INTERNET ARCHIVE SEARCH
# ============================================================

def search_internet_archive(
    query,
    target_count,
    seen_items,
):

    print()
    print(
        f"Searching Internet Archive: {query}"
    )

    params = {
        "q": query,
        "fl[]": [
            "identifier",
            "title",
            "description",
            "creator",
            "subject",
            "date",
        ],
        "rows": min(
            target_count,
            SEARCH_ROWS,
        ),
        "page": 1,
        "output": "json",
    }

    try:

        response = requests.get(
            IA_ADVANCED_SEARCH_URL,
            params=params,
            headers=HEADERS,
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

    except Exception as error:

        print(
            f"  Search failed: {error}"
        )

        return []

    docs = (
        data
        .get("response", {})
        .get("docs", [])
    )

    results = []

    for doc in docs:

        identifier = doc.get(
            "identifier"
        )

        if not identifier:
            continue

        if identifier in seen_items:
            continue

        seen_items.add(
            identifier
        )

        results.append(
            doc
        )

        if len(results) >= target_count:
            break

    print(
        f"  Found {len(results)} archive items."
    )

    return results


# ============================================================
# ITEM METADATA
# ============================================================

def get_item_metadata(
    identifier,
):

    url = (
        IA_METADATA_URL
        + quote(
            identifier,
            safe="",
        )
    )

    try:

        response = requests.get(
            url,
            headers=HEADERS,
            timeout=30,
        )

        response.raise_for_status()

        return response.json()

    except Exception as error:

        print(
            f"  Metadata failed: {error}"
        )

        return None


# ============================================================
# AUDIO FILE DISCOVERY
# ============================================================

def get_audio_files(
    item_metadata,
):

    files = item_metadata.get(
        "files",
        [],
    )

    audio_files = []

    for file_info in files:

        name = file_info.get(
            "name",
            "",
        )

        if not name:
            continue

        extension = get_extension(
            name
        )

        if extension is None:
            continue

        lower_name = name.lower()

        if (
            "_files.xml" in lower_name
            or "_meta.sqlite" in lower_name
            or "_meta.xml" in lower_name
            or "_scandata.xml" in lower_name
        ):
            continue

        size = 0

        try:
            size = int(
                file_info.get(
                    "size",
                    0,
                )
                or 0
            )
        except (
            TypeError,
            ValueError,
        ):
            size = 0

        audio_files.append(
            {
                "name": name,
                "extension": extension,
                "size": size,
                "format": file_info.get(
                    "format",
                    "",
                ),
            }
        )

    return audio_files


# ============================================================
# SELECT AUDIO
# ============================================================

def select_audio_file(
    audio_files,
):

    if not audio_files:
        return None

    # Prefer MP3.
    preferred = [
        ".mp3",
        ".m4a",
        ".ogg",
        ".oga",
        ".opus",
        ".flac",
        ".wav",
        ".aac",
    ]

    for extension in preferred:

        matches = [
            item
            for item in audio_files
            if item["extension"]
            == extension
        ]

        if not matches:
            continue

        # Prefer smaller files because we only
        # need a 30-second ringtone.
        matches.sort(
            key=lambda x: (
                x["size"]
                if x["size"] > 0
                else 10**18
            )
        )

        for match in matches:

            if (
                match["size"] == 0
                or match["size"]
                <= MAX_SOURCE_SIZE_BYTES
            ):
                return match

    return None


# ============================================================
# BUILD ITEM
# ============================================================

def build_item(
    search_doc,
    item_metadata,
    audio_file,
    category,
):

    metadata = item_metadata.get(
        "metadata",
        {},
    )

    identifier = metadata.get(
        "identifier",
        search_doc.get(
            "identifier",
            "",
        ),
    )

    title = clean_text(
        metadata.get(
            "title",
            search_doc.get(
                "title",
                identifier,
            ),
        )
    )

    creator = clean_text(
        metadata.get(
            "creator",
            search_doc.get(
                "creator",
                "",
            ),
        )
    )

    description = clean_text(
        metadata.get(
            "description",
            search_doc.get(
                "description",
                "",
            ),
        )
    )

    subject = clean_text(
        metadata.get(
            "subject",
            search_doc.get(
                "subject",
                "",
            ),
        )
    )

    date = clean_text(
        metadata.get(
            "date",
            search_doc.get(
                "date",
                "",
            ),
        )
    )

    filename = audio_file[
        "name"
    ]

    download_url = (
        IA_DOWNLOAD_URL
        + quote(
            identifier,
            safe="",
        )
        + "/"
        + quote(
            filename,
            safe="/",
        )
    )

    item_key = (
        identifier
        + "/"
        + filename
    )

    return {
        "identifier": identifier,
        "title": title,
        "creator": creator,
        "description": description,
        "subject": subject,
        "date": date,
        "filename": filename,
        "extension": audio_file[
            "extension"
        ],
        "format": audio_file[
            "format"
        ],
        "size": audio_file[
            "size"
        ],
        "download_url": download_url,
        "source": "Internet Archive",
        "source_page": (
            "https://archive.org/details/"
            + quote(
                identifier,
                safe="",
            )
        ),
        "source_hash": make_source_hash(
            item_key
        ),
        "category": category,
    }


# ============================================================
# FFMPEG CHECK
# ============================================================

def check_ffmpeg():

    try:

        subprocess.run(
            [
                "ffmpeg",
                "-version",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )

        subprocess.run(
            [
                "ffprobe",
                "-version",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )

        return True

    except (
        FileNotFoundError,
        subprocess.CalledProcessError,
    ):

        return False


# ============================================================
# AUDIO DURATION
# ============================================================

def get_duration(
    file_path,
):

    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(file_path),
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=30,
    )

    if result.returncode != 0:

        raise RuntimeError(
            "Could not determine audio duration."
        )

    return float(
        result.stdout.strip()
    )


# ============================================================
# DOWNLOAD SOURCE
# ============================================================

def download_source(
    item,
):

    TEMP_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    source_path = (
        TEMP_DIR
        / (
            item["source_hash"]
            + item["extension"]
        )
    )

    source_path.unlink(
        missing_ok=True
    )

    try:

        print(
            "  Downloading source audio..."
        )

        # IMPORTANT:
        # timeout is applied to connection AND
        # individual socket read operations.
        with requests.get(
            item["download_url"],
            headers=HEADERS,
            stream=True,
            timeout=(
                10,
                DOWNLOAD_TIMEOUT_SECONDS,
            ),
        ) as response:

            if response.status_code in {
                401,
                403,
                404,
            }:

                raise RuntimeError(
                    f"HTTP {response.status_code}"
                )

            response.raise_for_status()

            content_length = int(
                response.headers.get(
                    "content-length",
                    0,
                )
                or 0
            )

            if (
                content_length
                > MAX_SOURCE_SIZE_BYTES
            ):

                raise RuntimeError(
                    "Source file is too large "
                    f"({content_length / 1024 / 1024:.1f} MB)"
                )

            downloaded = 0

            with open(
                source_path,
                "wb",
            ) as output_file:

                progress = tqdm(
                    total=content_length
                    if content_length
                    else None,
                    unit="B",
                    unit_scale=True,
                    desc="  Source",
                    leave=False,
                )

                try:

                    for chunk in response.iter_content(
                        chunk_size=CHUNK_SIZE
                    ):

                        if not chunk:
                            continue

                        downloaded += len(
                            chunk
                        )

                        if (
                            downloaded
                            > MAX_SOURCE_SIZE_BYTES
                        ):

                            raise RuntimeError(
                                "Source file exceeded "
                                f"{MAX_SOURCE_SIZE_MB} MB"
                            )

                        output_file.write(
                            chunk
                        )

                        progress.update(
                            len(chunk)
                        )

                finally:

                    progress.close()

        if not source_path.exists():
            raise RuntimeError(
                "Source file was not created."
            )

        if source_path.stat().st_size == 0:

            raise RuntimeError(
                "Downloaded source is empty."
            )

        return source_path

    except (
        requests.Timeout,
        socket.timeout,
    ) as error:

        source_path.unlink(
            missing_ok=True
        )

        raise RuntimeError(
            "Download timed out."
        ) from error

    except requests.RequestException as error:

        source_path.unlink(
            missing_ok=True
        )

        raise RuntimeError(
            f"HTTP download error: {error}"
        ) from error

    except Exception:

        source_path.unlink(
            missing_ok=True
        )

        raise


# ============================================================
# CONVERT TO 30 SECOND MP3
# ============================================================

def convert_to_ringtone(
    source_path,
    output_path,
):

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    command = [
        "ffmpeg",
        "-y",

        "-i",
        str(source_path),

        "-ss",
        "0",

        "-t",
        str(MAX_DURATION_SECONDS),

        "-vn",

        "-codec:a",
        "libmp3lame",

        "-b:a",
        MP3_BITRATE,

        "-map_metadata",
        "-1",

        str(output_path),
    ]

    try:

        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=90,
        )

    except subprocess.TimeoutExpired as error:

        output_path.unlink(
            missing_ok=True
        )

        raise RuntimeError(
            "FFmpeg conversion timed out."
        ) from error

    if result.returncode != 0:

        output_path.unlink(
            missing_ok=True
        )

        raise RuntimeError(
            "FFmpeg failed:\n"
            + result.stderr[-1500:]
        )


# ============================================================
# OUTPUT PATH
# ============================================================

def create_output_path(
    item,
    category,
    index,
):

    category_dir = (
        RINGTONES_DIR
        / category
    )

    category_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    safe_title = sanitize_filename(
        item["title"]
    )

    filename = (
        f"{index:03d}_"
        f"{safe_title}_"
        f"{item['source_hash']}"
        f"{OUTPUT_EXTENSION}"
    )

    return (
        category_dir
        / filename
    )


# ============================================================
# FIND EXISTING SOURCE HASHES
# ============================================================

def get_existing_hashes(
    category,
):

    category_dir = (
        RINGTONES_DIR
        / category
    )

    hashes = set()

    if not category_dir.exists():
        return hashes

    for file_path in category_dir.glob(
        f"*{OUTPUT_EXTENSION}"
    ):

        name = file_path.stem

        # Hash is the last underscore-separated component.
        parts = name.rsplit(
            "_",
            1,
        )

        if len(parts) == 2:

            candidate = parts[1]

            if re.fullmatch(
                r"[a-f0-9]{12}",
                candidate,
            ):

                hashes.add(
                    candidate
                )

    return hashes


# ============================================================
# PROCESS ONE ITEM
# ============================================================

def process_item(
    item,
    category,
    index,
):

    output_path = create_output_path(
        item,
        category,
        index,
    )

    if output_path.exists():

        try:

            duration = get_duration(
                output_path
            )

            if duration <= (
                MAX_DURATION_SECONDS + 0.5
            ):

                print(
                    f"  Already exists: "
                    f"{output_path.name}"
                )

                return (
                    output_path,
                    duration,
                )

        except Exception:
            pass

        output_path.unlink(
            missing_ok=True
        )

    source_path = None

    try:

        source_path = download_source(
            item
        )

        print(
            "  Converting to 30-second MP3..."
        )

        convert_to_ringtone(
            source_path,
            output_path,
        )

        duration = get_duration(
            output_path
        )

        if duration > (
            MAX_DURATION_SECONDS + 0.5
        ):

            output_path.unlink(
                missing_ok=True
            )

            raise RuntimeError(
                f"Output is {duration:.2f}s. "
                f"Maximum is "
                f"{MAX_DURATION_SECONDS}s."
            )

        print(
            f"  ✓ Final ringtone: "
            f"{duration:.2f}s"
        )

        return (
            output_path,
            duration,
        )

    finally:

        if source_path:

            source_path.unlink(
                missing_ok=True
            )


# ============================================================
# SAVE METADATA
# ============================================================

def save_metadata(
    category,
    records,
):

    METADATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    metadata_path = (
        METADATA_DIR
        / f"{category}.json"
    )

    with open(
        metadata_path,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            records,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return metadata_path


# ============================================================
# CLEAN TEMP
# ============================================================

def cleanup_temp():

    if not TEMP_DIR.exists():
        return

    for item in TEMP_DIR.iterdir():

        try:

            if item.is_dir():

                shutil.rmtree(
                    item
                )

            else:

                item.unlink()

        except OSError:
            pass


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Emaan Islamic Ringtone Downloader"
        )
    )

    parser.add_argument(
        "--category",
        required=True,
        choices=sorted(
            CATEGORY_SEARCH_TERMS.keys()
        ),
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=5,
    )

    args = parser.parse_args()

    category = args.category
    requested_total = args.limit

    if requested_total <= 0:

        print(
            "ERROR: --limit must be greater than 0."
        )

        sys.exit(1)

    # --------------------------------------------------------
    # FFmpeg
    # --------------------------------------------------------

    if not check_ffmpeg():

        print()
        print(
            "ERROR: FFmpeg / FFprobe is not installed."
        )
        print()
        print(
            "Install with:"
        )
        print()
        print(
            "brew install ffmpeg"
        )
        print()

        sys.exit(1)

    # --------------------------------------------------------
    # Directories
    # --------------------------------------------------------

    RINGTONES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    METADATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    TEMP_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    cleanup_temp()

    # --------------------------------------------------------
    # Existing files
    # --------------------------------------------------------

    existing_count = (
        count_existing_ringtones(
            category
        )
    )

    if existing_count >= requested_total:

        print()
        print("=" * 65)
        print(
            "Target already reached"
        )
        print("=" * 65)
        print(
            f"Existing valid ringtones : "
            f"{existing_count}"
        )
        print(
            f"Requested total           : "
            f"{requested_total}"
        )
        print(
            f"Directory                 : "
            f"{RINGTONES_DIR / category}"
        )
        print("=" * 65)
        print()

        return

    remaining = (
        requested_total
        - existing_count
    )

    print()
    print("=" * 65)
    print(
        "Emaan Islamic Ringtone Downloader"
    )
    print("=" * 65)
    print(
        f"Category          : {category}"
    )
    print(
        f"Requested total   : {requested_total}"
    )
    print(
        f"Already downloaded: {existing_count}"
    )
    print(
        f"Still needed      : {remaining}"
    )
    print(
        f"Maximum length    : "
        f"{MAX_DURATION_SECONDS} seconds"
    )
    print(
        f"Output            : "
        f"MP3 {MP3_BITRATE}"
    )
    print(
        "Source            : Internet Archive"
    )
    print("=" * 65)

    # --------------------------------------------------------
    # SEARCH
    # --------------------------------------------------------

    candidates = []

    seen_items = set()

    search_terms = (
        CATEGORY_SEARCH_TERMS[
            category
        ]
    )

    # We only need enough candidates to fill the
    # remaining number. Search approximately 2x.
    target_candidates = max(
        remaining * 2,
        40,
    )

    for search_term in search_terms:

        if len(candidates) >= target_candidates:
            break

        results = search_internet_archive(
            search_term,
            SEARCH_ROWS,
            seen_items,
        )

        candidates.extend(
            results
        )

        time.sleep(0.5)

    print()
    print(
        f"Archive candidates found: "
        f"{len(candidates)}"
    )

    # --------------------------------------------------------
    # INSPECT AUDIO
    # --------------------------------------------------------

    print()
    print("=" * 65)
    print(
        "Finding usable audio"
    )
    print("=" * 65)

    audio_candidates = []

    seen_audio = set()

    for number, search_doc in enumerate(
        candidates[
            :MAX_ITEMS_TO_INSPECT
        ],
        start=1,
    ):

        identifier = search_doc.get(
            "identifier"
        )

        if not identifier:
            continue

        print(
            f"[{number}/{min(len(candidates), MAX_ITEMS_TO_INSPECT)}] "
            f"{identifier}"
        )

        metadata = get_item_metadata(
            identifier
        )

        if not metadata:

            continue

        audio_files = get_audio_files(
            metadata
        )

        if not audio_files:

            print(
                "  No supported audio files."
            )

            continue

        audio_file = select_audio_file(
            audio_files
        )

        if not audio_file:

            print(
                "  No suitable audio file."
            )

            continue

        item = build_item(
            search_doc,
            metadata,
            audio_file,
            category,
        )

        audio_key = (
            item["identifier"]
            + "/"
            + item["filename"]
        )

        if audio_key in seen_audio:
            continue

        seen_audio.add(
            audio_key
        )

        audio_candidates.append(
            item
        )

        print(
            f"  ✓ Audio: "
            f"{item['filename']}"
        )

        # We don't need hundreds of candidates.
        if len(audio_candidates) >= (
            remaining * 2
        ):

            break

        time.sleep(
            METADATA_DELAY_SECONDS
        )

    print()
    print(
        f"Usable audio candidates: "
        f"{len(audio_candidates)}"
    )

    # --------------------------------------------------------
    # EXISTING HASHES
    # --------------------------------------------------------

    existing_hashes = (
        get_existing_hashes(
            category
        )
    )

    # --------------------------------------------------------
    # PROCESS
    # --------------------------------------------------------

    records = []

    print()
    print("=" * 65)
    print(
        "Processing ringtones"
    )
    print("=" * 65)

    next_index = (
        existing_count + 1
    )

    for item in audio_candidates:

        # Stop as soon as target is reached.
        current_count = (
            existing_count
            + len(records)
        )

        if current_count >= requested_total:
            break

        # Skip if this exact source was already downloaded.
        if item["source_hash"] in existing_hashes:

            print()
            print(
                f"Skipping existing source: "
                f"{item['title']}"
            )

            continue

        print()
        print(
            f"[{current_count + 1}/{requested_total}] "
            f"{item['title']}"
        )

        try:

            output_path, duration = (
                process_item(
                    item,
                    category,
                    next_index,
                )
            )

            record = {
                "title": item[
                    "title"
                ],
                "filename": output_path.name,
                "category": category,
                "duration_seconds": round(
                    duration,
                    2,
                ),
                "creator": item.get(
                    "creator",
                    "",
                ),
                "description": item.get(
                    "description",
                    "",
                ),
                "subject": item.get(
                    "subject",
                    "",
                ),
                "date": item.get(
                    "date",
                    "",
                ),
                "source": (
                    "Internet Archive"
                ),
                "identifier": item[
                    "identifier"
                ],
                "source_url": item[
                    "download_url"
                ],
                "source_page": item[
                    "source_page"
                ],
                "source_filename": item[
                    "filename"
                ],
                "source_format": item[
                    "format"
                ],
                "source_hash": item[
                    "source_hash"
                ],
            }

            records.append(
                record
            )

            existing_hashes.add(
                item["source_hash"]
            )

            next_index += 1

        except Exception as error:

            print(
                f"  ✗ Skipped: {error}"
            )

        time.sleep(
            DOWNLOAD_DELAY_SECONDS
        )

    # --------------------------------------------------------
    # SAVE METADATA
    # --------------------------------------------------------

    metadata_path = save_metadata(
        category,
        records,
    )

    cleanup_temp()

    final_count = (
        count_existing_ringtones(
            category
        )
    )

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    print()
    print("=" * 65)
    print(
        "Download complete"
    )
    print("=" * 65)
    print(
        f"Requested total   : "
        f"{requested_total}"
    )
    print(
        f"Ringtones now     : "
        f"{final_count}"
    )
    print(
        f"New this run      : "
        f"{len(records)}"
    )
    print(
        f"Still needed      : "
        f"{max(0, requested_total - final_count)}"
    )
    print(
        f"Maximum duration  : "
        f"{MAX_DURATION_SECONDS} seconds"
    )
    print(
        f"Output directory  : "
        f"{RINGTONES_DIR / category}"
    )
    print(
        f"Metadata          : "
        f"{metadata_path}"
    )
    print("=" * 65)
    print()


if __name__ == "__main__":
    main()
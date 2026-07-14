import csv
from pathlib import Path

# ==========================================================
# CONFIGURATION
# ==========================================================

# Change only this value when generating another category
CATEGORY = "kaaba"

# Your Cloudflare R2 Public URL
R2_BASE_URL = "https://pub-5fe1ab41be6f4abf8e8fda19730ecfd9.r2.dev"

# ==========================================================
# PATHS
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DOWNLOADS_DIR = PROJECT_ROOT / "downloads" / CATEGORY

OUTPUT_DIR = PROJECT_ROOT / "uploads"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_CSV = OUTPUT_DIR / f"{CATEGORY}_supabase_import.csv"

# ==========================================================
# VALIDATION
# ==========================================================

if not DOWNLOADS_DIR.exists():
    print(f"❌ Folder not found: {DOWNLOADS_DIR}")
    exit()

images = sorted(DOWNLOADS_DIR.glob("*.jpg"))

if not images:
    print("❌ No images found.")
    exit()

# ==========================================================
# GENERATE CSV
# ==========================================================

rows = []

for image in images:

    filename = image.name

    file_key = f"static/{CATEGORY}/{filename}"

    url = f"{R2_BASE_URL}/{file_key}"

    title = (
        filename.replace(".jpg", "")
        .replace("_", " ")
        .title()
    )

    rows.append({
        "category": CATEGORY,
        "url": url,
        "type": "static",
        "title": title,
        "description": "",
        "file_url": url,
        "file_key": file_key,
        "status": "published"
    })

# ==========================================================
# WRITE CSV
# ==========================================================

with open(
    OUTPUT_CSV,
    "w",
    newline="",
    encoding="utf-8"
) as csvfile:

    writer = csv.DictWriter(
        csvfile,
        fieldnames=[
            "category",
            "url",
            "type",
            "title",
            "description",
            "file_url",
            "file_key",
            "status",
        ],
    )

    writer.writeheader()
    writer.writerows(rows)

print("\n" + "=" * 60)
print("✅ CSV Generated Successfully")
print("=" * 60)
print(f"Category : {CATEGORY}")
print(f"Images   : {len(rows)}")
print(f"Output   : {OUTPUT_CSV}")
print("=" * 60)
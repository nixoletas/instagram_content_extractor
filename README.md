# Instagram Content Extractor

Extract all public content (images, videos, captions, metadata) from any Instagram profile.

Uses [gallery-dl](https://github.com/mikf/gallery-dl) under the hood with your browser cookies for authentication — no API keys or tokens needed.

## Quick Start

```bash
# Clone the repo
git clone https://github.com/nickmiyasato/instagram_content_extractor.git
cd instagram_content_extractor

# Install dependencies
pip install -r requirements.txt

# Extract content from any profile
python extract.py <username>
```

## Requirements

- Python 3.9+
- A browser where you're logged into Instagram (Chrome, Firefox, Edge, Brave, Opera, or Safari)

## Usage

```bash
# Basic usage (uses Chrome cookies by default)
python extract.py nike

# Use a different browser
python extract.py nasa --browser firefox

# Use exported cookies file
python extract.py natgeo --cookies cookies.txt

# Custom output directory
python extract.py adidas --output ./adidas_data

# Limit number of posts
python extract.py nba --limit 50

# Images only (skip videos)
python extract.py apple --no-videos

# Skip the "close browser" prompt (for automation)
python extract.py microsoft --no-prompt --cookies cookies.txt
```

## Authentication

Instagram requires authentication to view profiles. This tool uses your existing browser session — **no passwords are stored or transmitted**.

### Option 1: Browser Cookies (recommended)

1. Log into Instagram in your browser
2. **Close the browser completely**
3. Run the script — it reads cookies directly from the browser's local storage

### Option 2: Cookies File

If browser cookie reading fails (common on Windows with Chrome due to DPAPI encryption):

1. Install the browser extension **"Get cookies.txt LOCALLY"**
2. Go to instagram.com (logged in)
3. Export cookies and save as `cookies.txt`
4. Run: `python extract.py <username> --cookies cookies.txt`

## Output

The script creates a folder `<username>_content/` with:

```
username_content/
├── content_summary.json     # Full summary with stats and metadata
├── <post_id>_01.jpg         # Post images
├── <post_id>_02.jpg         # Carousel slides
├── <post_id>_01.mp4         # Videos
├── <post_id>_01.json        # Per-post metadata
└── ...
```

### content_summary.json

Contains:
- **Profile info**: username, extraction date
- **Stats**: total posts, images, videos, likes, top hashtags
- **Posts**: caption, hashtags, date, likes, comments, media type for each post
- **File list**: all downloaded images and videos

## Options

| Flag | Short | Description |
|------|-------|-------------|
| `--browser` | `-b` | Browser to read cookies from (default: `chrome`) |
| `--cookies` | `-c` | Path to a `cookies.txt` file |
| `--output` | `-o` | Output directory (default: `./<username>_content`) |
| `--limit` | `-l` | Max number of posts to extract |
| `--no-videos` | | Skip video downloads |
| `--no-prompt` | | Skip the "close browser" prompt |

## License

MIT

#!/usr/bin/env python3
"""
Instagram Content Extractor

Extract all public content (images, videos, captions, metadata) from any
Instagram profile using gallery-dl and your browser cookies for authentication.

Usage:
    python extract.py <username>
    python extract.py <username> --browser firefox
    python extract.py <username> --cookies cookies.txt
    python extract.py <username> --output ./my_folder
    python extract.py <username> --no-videos
    python extract.py <username> --limit 50

Examples:
    python extract.py nike
    python extract.py nasa --browser edge --output ./nasa_content
    python extract.py natgeo --cookies cookies.txt --limit 100
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def extract_hashtags(text: str) -> list[str]:
    if not text:
        return []
    return re.findall(r"#(\w+)", text)


def check_gallery_dl():
    """Ensure gallery-dl is installed."""
    try:
        subprocess.run(
            [sys.executable, "-m", "gallery_dl", "--version"],
            capture_output=True, text=True, timeout=10,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("gallery-dl not found. Installing...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "gallery-dl"],
            check=True,
        )
        print("gallery-dl installed successfully.\n")


def run_gallery_dl(args: argparse.Namespace) -> bool:
    """Run gallery-dl to download all content from the profile."""
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    profile_url = f"https://www.instagram.com/{args.username}/"

    cmd = [sys.executable, "-m", "gallery_dl"]

    # Authentication
    cookies_path = Path(args.cookies) if args.cookies else None
    if cookies_path and cookies_path.exists():
        print(f"Using cookies file: {cookies_path}")
        cmd += ["--cookies", str(cookies_path)]
    else:
        print(f"Using cookies from: {args.browser}")
        cmd += ["--cookies-from-browser", args.browser]

    # Output config
    cmd += [
        "--directory", str(output_dir),
        "--write-metadata",
        "--filename", "{post_id}_{num:>02}.{extension}",
    ]

    # Options
    if args.no_videos:
        cmd += ["--filter", "extension not in ('mp4', 'webm')"]

    if args.limit:
        cmd += ["--range", f"1-{args.limit}"]

    cmd.append(profile_url)

    print(f"\nExtracting @{args.username}...")
    print(f"Output: {output_dir}\n")

    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    for line in process.stdout:
        line = line.strip()
        if line:
            print(line)

    process.wait()

    if process.returncode != 0:
        print(f"\ngallery-dl exited with code {process.returncode}")
        if "cookies" in str(process.returncode).lower() or process.returncode == 1:
            print("\nTroubleshooting:")
            print(f"  1. Make sure you are logged into Instagram in {args.browser}")
            print(f"  2. Close {args.browser} completely before running this script")
            print("  3. Or export cookies manually with a browser extension:")
            print('     Install "Get cookies.txt LOCALLY" and save as cookies.txt')
            print(f"     Then run: python extract.py {args.username} --cookies cookies.txt")
        return False

    return True


def build_summary(username: str, output_dir: Path) -> dict:
    """Analyze downloaded files and generate a content summary."""
    print("\nBuilding content summary...")

    summary_file = output_dir / "content_summary.json"
    posts_data = []
    post_index = 0

    # Parse metadata JSON files
    for json_file in sorted(output_dir.rglob("*.json")):
        if json_file.name == "content_summary.json":
            continue
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            caption = data.get("description", data.get("caption", ""))
            post_index += 1

            post_info = {
                "index": post_index,
                "post_id": data.get("post_id", ""),
                "shortcode": data.get("shortcode", ""),
                "caption": caption,
                "hashtags": extract_hashtags(caption),
                "date": str(data.get("date", "")),
                "likes": data.get("likes", 0),
                "comments": data.get("comments", 0),
                "media_type": data.get("typename", data.get("media_type", "")),
            }
            posts_data.append(post_info)
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue

    # Count downloaded files
    images = list(output_dir.rglob("*.jpg")) + list(output_dir.rglob("*.jpeg")) + list(output_dir.rglob("*.png"))
    videos = list(output_dir.rglob("*.mp4")) + list(output_dir.rglob("*.webm"))

    # Deduplicate posts
    seen = set()
    unique_posts = []
    for p in posts_data:
        key = p.get("shortcode") or p.get("post_id") or p["index"]
        if key not in seen:
            seen.add(key)
            unique_posts.append(p)

    # Top hashtags
    tag_counts: dict[str, int] = {}
    for p in unique_posts:
        for tag in p.get("hashtags", []):
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
    top_hashtags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:20]

    total_likes = sum(p.get("likes", 0) for p in unique_posts if isinstance(p.get("likes"), int))

    summary = {
        "profile": {
            "username": username,
            "extracted_at": datetime.now().isoformat(),
        },
        "stats": {
            "total_posts": len(unique_posts),
            "total_images": len(images),
            "total_videos": len(videos),
            "total_likes": total_likes,
            "avg_likes": round(total_likes / max(len(unique_posts), 1)),
            "top_hashtags": [{"tag": t, "count": c} for t, c in top_hashtags],
        },
        "posts": unique_posts,
        "files": {
            "images": [str(f.relative_to(output_dir)) for f in sorted(images)],
            "videos": [str(f.relative_to(output_dir)) for f in sorted(videos)],
        },
    }

    summary_file.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(
        description="Extract all content from any Instagram profile.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python extract.py nike
  python extract.py nasa --browser firefox
  python extract.py natgeo --cookies cookies.txt --output ./natgeo
  python extract.py adidas --limit 50 --no-videos
        """,
    )
    parser.add_argument(
        "username",
        help="Instagram username to extract (without @)",
    )
    parser.add_argument(
        "--browser", "-b",
        default="chrome",
        choices=["chrome", "firefox", "edge", "brave", "opera", "safari"],
        help="Browser to read cookies from (default: chrome)",
    )
    parser.add_argument(
        "--cookies", "-c",
        default=None,
        help="Path to a cookies.txt file (Netscape format) instead of reading from browser",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Output directory (default: ./<username>_content)",
    )
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=None,
        help="Maximum number of posts to extract",
    )
    parser.add_argument(
        "--no-videos",
        action="store_true",
        help="Skip video downloads (images only)",
    )
    parser.add_argument(
        "--no-prompt",
        action="store_true",
        help="Skip the 'close your browser' prompt",
    )

    args = parser.parse_args()

    # Default output directory
    if args.output is None:
        args.output = f"./{args.username}_content"

    print("=" * 60)
    print(f"  Instagram Content Extractor")
    print(f"  Target: @{args.username}")
    print("=" * 60)

    # Check dependencies
    check_gallery_dl()

    # Prompt to close browser
    if not args.no_prompt and not args.cookies:
        print()
        print(f"IMPORTANT: Close {args.browser.upper()} before continuing!")
        print("(The browser must be closed to read cookies)")
        print()
        input("Press ENTER when the browser is closed...")

    # Extract
    output_dir = Path(args.output)
    success = run_gallery_dl(args)

    if success:
        summary = build_summary(args.username, output_dir)
        print(f"\n{'=' * 60}")
        print(f"  DONE!")
        print(f"  Output:    {output_dir.resolve()}")
        print(f"  Summary:   {output_dir.resolve() / 'content_summary.json'}")
        print(f"  Images:    {summary['stats']['total_images']}")
        print(f"  Videos:    {summary['stats']['total_videos']}")
        print(f"  Posts:     {summary['stats']['total_posts']}")
        if summary['stats']['total_likes'] > 0:
            print(f"  Avg likes: {summary['stats']['avg_likes']}")
        print(f"{'=' * 60}")
    else:
        print("\nAttempting to build summary from partial download...")
        build_summary(args.username, output_dir)


if __name__ == "__main__":
    main()

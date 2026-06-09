"""
car_image.py — Fetch car image CDN URLs from Wikimedia Commons imageinfo API.
Returns direct upload.wikimedia.org URLs — no proxy needed, browser loads directly.
"""

from __future__ import annotations
import logging
from typing import Optional
import requests

logger = logging.getLogger(__name__)

SESSION = requests.Session()
SESSION.headers.update({
    # Wikimedia requires a descriptive User-Agent or it blocks the request
    "User-Agent": "AutoDiag/1.0 (car diagnostic web app; https://github.com/youruser/autodiag)"
})

SKIP_WORDS = ("logo", "icon", "map", "flag", "badge", "emblem", "coa", "coat_of_arms", "symbol")


def fetch_car_image_url(brand: str, model: str, year: int) -> Optional[str]:
    queries = [
        f"{year} {brand} {model}",
        f"{brand} {model} {year}",
        f"{brand} {model}",
    ]
    for query in queries:
        url = _search_and_resolve(query)
        if url:
            logger.info(f"Image found for '{query}': {url[:80]}")
            return url
    logger.warning(f"No image found for {brand} {model} {year}")
    return None


def _search_and_resolve(query: str) -> Optional[str]:
    """Search Commons for files, then resolve each hit to its real CDN URL via imageinfo."""

    # Step 1: find matching file titles
    try:
        resp = SESSION.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action":      "query",
                "list":        "search",
                "srsearch":    query,
                "srnamespace": 6,
                "srlimit":     15,
                "format":      "json",
            },
            timeout=8,
        )
        resp.raise_for_status()
        hits = resp.json().get("query", {}).get("search", [])
    except Exception as e:
        logger.debug(f"Commons search failed for '{query}': {e}")
        return None

    # Filter to photo-like files only
    titles = []
    for hit in hits:
        title = hit.get("title", "")
        lower = title.lower()
        if any(s in lower for s in SKIP_WORDS):
            continue
        if not any(lower.endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp")):
            continue
        titles.append(title)

    if not titles:
        return None

    # Step 2: batch-resolve to real CDN thumbnail URLs via imageinfo
    try:
        resp = SESSION.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action":    "query",
                "titles":    "|".join(titles[:5]),   # max 5 at a time
                "prop":      "imageinfo",
                "iiprop":    "url",
                "iiurlwidth": 800,
                "format":    "json",
            },
            timeout=8,
        )
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
    except Exception as e:
        logger.debug(f"imageinfo lookup failed: {e}")
        return None

    for page in pages.values():
        ii = page.get("imageinfo", [{}])
        thumb = ii[0].get("thumburl") or ii[0].get("url")
        if thumb and thumb.startswith("https://upload.wikimedia.org"):
            return thumb

    return None
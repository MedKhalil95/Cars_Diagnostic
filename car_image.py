"""Find publicly hosted car photos from Wikimedia Commons and Wikipedia."""

from __future__ import annotations

import logging
import re
from typing import Optional

import requests

logger = logging.getLogger(__name__)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": (
        "AutoDiag/1.0 (car diagnostic web app; "
        "https://github.com/MedKhalil95/Cars_Diagnostic)"
    )
})

SKIP_WORDS = ("logo", "icon", "map", "flag", "badge", "emblem", "coa", "coat_of_arms", "symbol")
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")


def _clean(value: str) -> str:
    return " ".join(value.split())


def fetch_car_image_url(brand: str, model: str, year: int) -> Optional[str]:
    brand = _clean(brand)
    model = _clean(model)
    year_text = str(year).strip()
    if not brand or not model:
        return None

    queries = []
    for query in (
        f"{year_text} {brand} {model}",
        f"{brand} {model}",
        re.sub(r"[^\w]+", " ", f"{brand} {model}").strip(),
    ):
        query = _clean(query)
        if query and query.casefold() not in {item.casefold() for item in queries}:
            queries.append(query)

    for query in queries:
        image_url = _search_commons(query)
        if image_url:
            logger.info("Found a Commons image for %s", query)
            return image_url

    image_url = _search_wikipedia(brand, model)
    if image_url:
        logger.info("Found a Wikipedia image for %s %s", brand, model)
        return image_url

    logger.info("No image found for %s %s %s", brand, model, year_text)
    return None


def _search_commons(query: str) -> Optional[str]:
    """Search Commons for image files, then resolve their thumbnail URLs."""
    try:
        response = SESSION.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srnamespace": 6,
                "srlimit": 20,
                "format": "json",
            },
            timeout=8,
        )
        response.raise_for_status()
        hits = response.json().get("query", {}).get("search", [])
    except (requests.RequestException, ValueError, AttributeError) as exc:
        logger.debug("Commons search failed for %r: %s", query, exc)
        return None

    titles = []
    for hit in hits:
        title = hit.get("title", "")
        lower_title = title.lower()
        if any(word in lower_title for word in SKIP_WORDS):
            continue
        if not lower_title.endswith(IMAGE_EXTENSIONS):
            continue
        titles.append(title)

    if not titles:
        return None

    try:
        response = SESSION.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "titles": "|".join(titles[:10]),
                "prop": "imageinfo",
                "iiprop": "url",
                "iiurlwidth": 1000,
                "format": "json",
            },
            timeout=8,
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
    except (requests.RequestException, ValueError, AttributeError) as exc:
        logger.debug("Commons image lookup failed: %s", exc)
        return None

    for page in pages.values():
        image_info = page.get("imageinfo", [{}])
        image_url = image_info[0].get("thumburl") or image_info[0].get("url")
        if image_url and image_url.startswith("https://upload.wikimedia.org/"):
            return image_url
    return None


def _search_wikipedia(brand: str, model: str) -> Optional[str]:
    """Use a matching vehicle article's lead image when Commons search misses."""
    try:
        response = SESSION.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": f"{brand} {model} car",
                "gsrnamespace": 0,
                "gsrlimit": 8,
                "prop": "pageimages",
                "piprop": "thumbnail",
                "pithumbsize": 1000,
                "format": "json",
            },
            timeout=8,
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
    except (requests.RequestException, ValueError, AttributeError) as exc:
        logger.debug("Wikipedia image search failed for %s %s: %s", brand, model, exc)
        return None

    normalized_model = re.sub(r"[^\w]+", "", model).casefold()
    normalized_brand = re.sub(r"[^\w]+", "", brand).casefold()
    ordered_pages = sorted(pages.values(), key=lambda page: page.get("index", 0))
    for page in ordered_pages:
        normalized_title = re.sub(r"[^\w]+", "", page.get("title", "")).casefold()
        if normalized_model not in normalized_title or normalized_brand not in normalized_title:
            continue
        image_url = page.get("thumbnail", {}).get("source")
        if image_url and image_url.startswith("https://upload.wikimedia.org/"):
            return image_url

    return None

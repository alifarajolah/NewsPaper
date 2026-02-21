import re
from dataclasses import dataclass
from typing import Optional, Iterable

import requests
from bs4 import BeautifulSoup

try:
    import feedparser
except Exception:
    feedparser = None

from django.utils import timezone

from news.models import Category, NewsItem


@dataclass
class RssItem:
    title: str
    body: str
    published_at: timezone.datetime
    source_name: str
    source_url: str
    image_url: Optional[str]


def _clean_html(text: str) -> str:
    if not text:
        return ""
    # Strip html tags
    soup = BeautifulSoup(text, "html.parser")
    # Remove scripts/styles
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text("\n", strip=True)


def _extract_image_url(entry) -> Optional[str]:
    # common RSS media fields
    for key in ("media_content", "media_thumbnail"):
        mc = getattr(entry, key, None)
        if mc and isinstance(mc, list):
            url = mc[0].get("url")
            if url:
                return url
    # enclosure
    links = getattr(entry, "links", None) or []
    for l in links:
        if l.get("rel") == "enclosure" and (l.get("type") or "").startswith("image"):
            if l.get("href"):
                return l["href"]
    # img inside summary/description
    html = getattr(entry, "summary", None) or getattr(entry, "description", None) or ""
    m = re.search(r"<img[^>]+src=['\"]([^'\"]+)['\"]", html, re.IGNORECASE)
    if m:
        return m.group(1)
    return None


def fetch_rss(url: str, timeout: int = 20) -> list[RssItem]:

    if feedparser is None:
        raise RuntimeError("feedparser not installed. Run: pip install feedparser")

    # feedparser can fetch itself, but requests gives us nicer timeouts.
    resp = requests.get(url, timeout=timeout, headers={
        "User-Agent": "Mozilla/5.0 (NewsSphere3D)",
        "Accept-Language": "fa,en;q=0.7",
    })
    resp.raise_for_status()

    feed = feedparser.parse(resp.content)
    source_name = (feed.feed.get("title") or "RSS")

    out: list[RssItem] = []
    for e in feed.entries:
        title = (getattr(e, "title", "") or "").strip() or "(بدون عنوان)"
        link = (getattr(e, "link", "") or "").strip()
        # Build body from summary/content
        body_html = ""
        if getattr(e, "content", None):
            try:
                body_html = e.content[0].value
            except Exception:
                body_html = ""
        if not body_html:
            body_html = getattr(e, "summary", None) or getattr(e, "description", None) or ""
        body = _clean_html(body_html) or title

        # published time
        dt = timezone.now()
        if getattr(e, "published_parsed", None):
            try:
                dt = timezone.datetime(*e.published_parsed[:6], tzinfo=timezone.get_current_timezone())
            except Exception:
                dt = timezone.now()

        image_url = _extract_image_url(e)

        out.append(RssItem(
            title=title,
            body=body,
            published_at=dt,
            source_name=source_name,
            source_url=link,
            image_url=image_url,
        ))

    return out


def import_rss_items(items: Iterable[RssItem], category_code: str) -> int:
    Category.bootstrap_defaults()
    category = Category.objects.get(code=category_code)

    created = 0
    for it in items:
        # Deduplicate by URL if possible, else by (title, published date)
        lookup = {}
        if it.source_url:
            lookup = {"source_url": it.source_url}
        else:
            lookup = {"title": it.title, "published_at": it.published_at}

        obj, is_created = NewsItem.objects.get_or_create(
            **lookup,
            defaults={
                "title": it.title,
                "body": it.body,
                "category": category,
                "published_at": it.published_at,
                "view_counter": 0,
                "source_name": it.source_name,
                "source_url": it.source_url,
                "image_url": it.image_url or "",
            },
        )
        if is_created:
            created += 1
        else:
            # Update image_url if new
            if it.image_url and not obj.image and not obj.image_url:
                obj.image_url = it.image_url
                obj.save(update_fields=["image_url"])
    return created

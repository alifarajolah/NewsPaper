import re
import os
from dataclasses import dataclass
from typing import Optional, Iterable

import requests
from bs4 import BeautifulSoup
from dateutil import parser as date_parser
from django.core.files.base import ContentFile
from django.utils import timezone

from news.models import Category, NewsItem

TELEGRAM_CHANNEL_URLS = [
    "https://t.me/s/Farsna",
]

KEYWORDS = {
    "Technology": ["فناوری", "هوش", "چت‌بات", "چت بات", "اپلیکیشن", "نرم‌افزار", "مایکروسافت", "گوگل", "اپل", "ChatGPT", "AI", "هوش مصنوعی"],
    "Economics": ["اقتصاد", "طلا", "سکه", "بورس", "ارز", "دلار", "نرخ", "تورم", "یارانه", "قیمت", "اونس"],
    "Sports": ["ورزش", "فوتبال", "گل", "لیگ", "جام", "تیم", "مربی", "بازیکن", "المپیک", "جام جهانی"],
    "Health": ["سلامت", "پزشکی", "بیماری", "واکسن", "ایدز", "HIV", "دارو", "بهداشت", "درمان"],
}

@dataclass
class TelegramPost:
    external_id: str
    title: str
    body: str
    published_at: Optional[timezone.datetime]
    views: Optional[int]
    source_url: str
    image_url: Optional[str]

def _guess_category(text: str) -> str:
    t = text or ""

    if "@Sportfars" in t or "@sportfars" in t:
        return "Sports"
    if "@FarsnaTech" in t or "@FarsTech" in t:
        return "Technology"
    if "فارس اقتصادی" in t or "@Farseconomy" in t:
        return "Economics"

    for code, kws in KEYWORDS.items():
        for kw in kws:
            if kw in t:
                return code

    return "Politics"

def _extract_title_and_body(text: str) -> tuple[str, str]:
    text = (text or "").strip()
    if not text:
        return ("(بدون عنوان)", "")
    # First line as title
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return ("(بدون عنوان)", text)
    title = lines[0]
    body = "\n".join(lines[1:]).strip()
    if not body:
        body = text
    return title, body

def fetch_telegram_posts(url: str, limit: int = 30, timeout: int = 15) -> list[TelegramPost]:
    headers = {
        "User-Agent": "Mozilla/5.0 (NewsSphere3D; +https://example.com) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept-Language": "fa,en;q=0.8",
    }
    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    messages = soup.select(".tgme_widget_message")
    posts: list[TelegramPost] = []

    for msg in messages:
        external_id = msg.get("data-post") or ""
        if not external_id:
            continue

        text_div = msg.select_one(".tgme_widget_message_text")
        raw_text = text_div.get_text("\n", strip=True) if text_div else ""
        title, body = _extract_title_and_body(raw_text)

        time_tag = msg.select_one("time")
        published_at = None
        if time_tag and time_tag.has_attr("datetime"):
            try:
                published_at = date_parser.isoparse(time_tag["datetime"])
                if timezone.is_naive(published_at):
                    published_at = timezone.make_aware(published_at)
            except Exception:
                published_at = None

        views_tag = msg.select_one(".tgme_widget_message_views")
        views = None
        if views_tag:
            vtxt = views_tag.get_text(strip=True).replace(",", "")
            try:
                views = int(vtxt)
            except Exception:
                views = None

        # Source URL to the telegram post
        source_url = f"https://t.me/{external_id}"

        # Image extraction (Telegram uses background-image in style)
        image_url = None
        photo_wrap = msg.select_one(".tgme_widget_message_photo_wrap")
        if photo_wrap:
            style = photo_wrap.get("style", "")
            m = re.search(r"url\('(.*?)'\)", style)
            if m:
                image_url = m.group(1)

        posts.append(TelegramPost(
            external_id=external_id,
            title=title,
            body=body,
            published_at=published_at,
            views=views,
            source_url=source_url,
            image_url=image_url,
        ))
        if len(posts) >= limit:
            break

    return posts

def import_posts(posts: Iterable[TelegramPost], download_images: bool = True) -> int:
    Category.bootstrap_defaults()
    created = 0

    for p in posts:
        full_text = (p.title + "\n" + p.body).strip()
        cat_code = _guess_category(full_text)
        category = Category.objects.get(code=cat_code)

        obj, is_created = NewsItem.objects.get_or_create(
            external_id=p.external_id,
            defaults={
                "title": p.title,
                "body": p.body,
                "category": category,
                "published_at": p.published_at or timezone.now(),
                "view_counter": 0,
                "source_name": "خبرگزاری فارس (تلگرام)",
                "source_url": p.source_url,
                "image_url": p.image_url or "",
            },
        )
        if not is_created:
            # Update title/body if changed (live update scenario)
            changed = False
            if obj.title != p.title and p.title:
                obj.title = p.title
                changed = True
            if obj.body != p.body and p.body:
                obj.body = p.body
                changed = True
            if changed:
                obj.updated_at = timezone.now()
                obj.save()

            # Also store remote image URL if we don't have an image yet.
            if p.image_url and not obj.image and not obj.image_url:
                obj.image_url = p.image_url
                obj.save(update_fields=["image_url", "updated_at"])

        # Keep image_url even if we don't download the actual file
        if p.image_url and (not obj.image_url):
            obj.image_url = p.image_url
            obj.save(update_fields=["image_url"])

        if is_created and download_images and p.image_url:
            try:
                img_resp = requests.get(p.image_url, timeout=15)
                img_resp.raise_for_status()
                filename = f"tg_{p.external_id.replace('/', '_')}.jpg"
                obj.image.save(filename, ContentFile(img_resp.content), save=True)
            except Exception:
                pass

        if is_created:
            created += 1

    return created

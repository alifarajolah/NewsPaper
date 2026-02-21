# -*- coding: utf-8 -*-

"""Load (up to) 10,000 news items.

Strategy:
  1) Try to import real items from multiple sources (Telegram Fars + RSS).
  2) If the network is unavailable or the sources provide fewer items,
     fill the remaining count with high-quality offline demo items so the UI
     always has lots of content to show.

This command is designed for student environments where internet access may
be inconsistent.
"""

from __future__ import annotations

import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from news.models import Category, NewsItem
from news.importers.telegram_fars import fetch_telegram_posts, import_posts, TELEGRAM_CHANNEL_URLS
from news.importers.sources import RSS_SOURCES
from news.importers.rss_bulk import fetch_rss, import_rss_items


SYNTH_SOURCES = [
    "خبرگزاری فارس",
    "ایرنا",
    "ایسنا",
    "مهر",
    "تسنیم",
    "BBC",
    "Reuters",
]

TITLE_BANK = {
    "Politics": [
        "آخرین تحولات سیاسی و واکنش‌ها در سطح منطقه",
        "گزارش تحلیلی: سناریوهای پیش‌رو و اثرات تصمیمات جدید",
        "نشست رسمی: محورهای اصلی گفت‌وگوها و برنامه زمان‌بندی",
        "بررسی یک مصوبه؛ نکات کلیدی و پیامدهای اجرایی",
    ],
    "Economics": [
        "بازار امروز: نوسان محدود و عوامل اثرگذار",
        "تحلیل اقتصادی: روند تورم و شاخص‌های کلیدی",
        "گزارش بورس: تغییرات نمادهای بزرگ و حجم معاملات",
        "طلا و ارز: واکنش بازار به سیگنال‌های جدید",
    ],
    "Technology": [
        "گزارش فناوری: روندهای جدید هوش مصنوعی و کاربردهای روزمره",
        "امنیت سایبری: توصیه‌های مهم برای کاربران",
        "محصولات دیجیتال: بررسی تغییرات بازار گجت‌ها",
        "زیرساخت دیجیتال: نقش 5G در صنایع",
    ],
    "Sports": [
        "گزارش مسابقه: نتیجه مهم و تغییرات جدول",
        "تمرینات تیم: برنامه آماده‌سازی و نکات فنی",
        "نقل‌وانتقالات: مذاکرات برای جذب بازیکنان",
        "آنالیز فنی: داده‌محوری در بهبود عملکرد",
    ],
    "Health": [
        "توصیه‌های پزشکی: پیشگیری از بیماری‌های فصلی",
        "سبک زندگی: تحرک روزانه و سلامت قلب",
        "تغذیه سالم: نکات کاربردی و یافته‌های جدید",
        "سلامت روان: مدیریت استرس و خواب باکیفیت",
    ],
}

BODY_BANK = [
    """در گزارش امروز، چند نکته کلیدی درباره روندهای اخیر بررسی شد.
کارشناسان تأکید کردند که شفافیت اطلاعات و تصمیم‌گیری مرحله‌ای می‌تواند ریسک‌ها را کاهش دهد.
همچنین پیشنهاد شد نتایج به‌صورت دوره‌ای منتشر و ارزیابی عملکرد انجام شود.""",
    """بر اساس داده‌های جدید، تغییرات قابل توجهی در رفتار کاربران و بازار مشاهده می‌شود.
متخصصان توصیه می‌کنند برای تصمیم‌های مهم، مدیریت ریسک و نگاه میان‌مدت در نظر گرفته شود.
جزئیات تکمیلی پس از انتشار گزارش رسمی اعلام خواهد شد.""",
    """در رویداد اخیر، تمرکز اصلی روی بهبود فرآیندها و افزایش کیفیت خدمات بود.
تحلیلگران می‌گویند هم‌افزایی بین بخش‌ها و پایش مستمر می‌تواند اثرگذاری اقدامات را بالا ببرد.
در پایان، بر اهمیت آموزش و اطلاع‌رسانی دقیق تأکید شد.""",
]

UNSPLASH_TAGS = {
    "Politics": "politics,parliament,government",
    "Economics": "finance,stock,market",
    "Technology": "technology,ai,computer",
    "Sports": "sports,football,stadium",
    "Health": "health,medical,wellness",
}


class Command(BaseCommand):
    help = "Load ~10,000 diverse news items (real when possible + offline fill)."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=10000, help="Target number of items")
        parser.add_argument("--wipe", action="store_true", help="Delete existing news before loading")
        parser.add_argument("--real-limit", type=int, default=250, help="Max items to fetch per real source")

    def handle(self, *args, **options):
        target = int(options["count"])
        wipe = bool(options["wipe"])
        real_limit = int(options["real_limit"])

        Category.bootstrap_defaults()

        if wipe:
            NewsItem.objects.all().delete()

        created_real = 0

        # 1) Telegram (Fars)
        for url in TELEGRAM_CHANNEL_URLS:
            try:
                posts = fetch_telegram_posts(url, limit=min(real_limit, 400))
                created_real += import_posts(posts, download_images=False)
            except Exception:
                pass

        # 2) RSS sources
        for src in RSS_SOURCES:
            if src.get("kind") == "telegram":
                continue
            try:
                items = fetch_rss(src["url"])
                # cap per source
                items = items[:real_limit]
                created_real += import_rss_items(items, src["category"])
            except Exception:
                continue

        # 3) Fill remaining with offline high-quality content (diverse + images)
        existing = NewsItem.objects.count()
        remaining = max(0, target - existing)

        if remaining:
            self.stdout.write(self.style.WARNING(f"Real import created {created_real} items; generating {remaining} offline items…"))

        now = timezone.now()
        cats = list(Category.objects.all())
        for i in range(remaining):
            cat = cats[i % len(cats)]
            code = cat.code
            title = random.choice(TITLE_BANK[code])
            body = random.choice(BODY_BANK)
            src_name = random.choice(SYNTH_SOURCES)
            # Spread published_at across the last 60 days
            published_at = now - timedelta(hours=random.randint(0, 60 * 24))
            # Give it a "realistic" initial popularity
            views = int(max(0, random.gauss(350, 220)))

            # Use Unsplash Source endpoint for real images without downloading.
            # (Works online; if offline, placeholders will be used.)
            tag = UNSPLASH_TAGS.get(code, "news")
            image_url = f"https://source.unsplash.com/featured/800x500?{tag}&sig={existing + i}"

            NewsItem.objects.create(
                title=f"{title} #{existing + i + 1}",
                body=body,
                category=cat,
                view_counter=views,
                published_at=published_at,
                source_name=src_name,
                source_url="",
                image_url=image_url,
            )

        self.stdout.write(self.style.SUCCESS(f"Done ✅ Total news: {NewsItem.objects.count()}"))

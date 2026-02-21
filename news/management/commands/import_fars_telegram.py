from django.core.management.base import BaseCommand
from news.importers.telegram_fars import TELEGRAM_CHANNEL_URLS, fetch_telegram_posts, import_posts

class Command(BaseCommand):
    help = "Import real news from Fars Telegram public pages (t.me/s/...)."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=30, help="Max posts to fetch from each url")
        parser.add_argument("--no-images", action="store_true", help="Do not download images")
        parser.add_argument("--url", action="append", default=[], help="Custom telegram channel URL (repeatable)")

    def handle(self, *args, **options):
        limit = options["limit"]
        download_images = not options["no_images"]
        urls = options["url"] or TELEGRAM_CHANNEL_URLS

        total_created = 0
        for url in urls:
            self.stdout.write(self.style.NOTICE(f"Fetching: {url} (limit={limit})"))
            try:
                posts = fetch_telegram_posts(url, limit=limit)
                created = import_posts(posts, download_images=download_images)
                total_created += created
                self.stdout.write(self.style.SUCCESS(f"Imported {created} new posts from {url}"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Failed for {url}: {e}"))

        self.stdout.write(self.style.SUCCESS(f"Done. Total new posts: {total_created}"))

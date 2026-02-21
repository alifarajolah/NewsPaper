import uuid
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

class Category(models.Model):
    CODE_CHOICES = [
        ("Technology", "فناوری"),
        ("Politics", "سیاست"),
        ("Economics", "اقتصاد"),
        ("Sports", "ورزش"),
        ("Health", "سلامت"),
    ]
    code = models.CharField(max_length=32, unique=True, choices=CODE_CHOICES)
    title_fa = models.CharField(max_length=64)
    description = models.CharField(max_length=160, blank=True)
    icon = models.CharField(max_length=32, default="sparkles")  # used by UI (lucide icon name)

    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.title_fa

    @staticmethod
    def bootstrap_defaults():
        defaults = {
            "Technology": ("فناوری", "هوش مصنوعی، گجت‌ها و دنیای دیجیتال", "cpu"),
            "Politics": ("سیاست", "تحلیل، دیپلماسی و خبرهای مهم", "landmark"),
            "Economics": ("اقتصاد", "بازار، ارز، طلا و کسب‌وکار", "badge-dollar-sign"),
            "Sports": ("ورزش", "فوتبال، لیگ‌ها و رویدادهای ورزشی", "trophy"),
            "Health": ("سلامت", "پزشکی، سبک زندگی و تندرستی", "heart-pulse"),
        }
        for code, (title_fa, desc, icon) in defaults.items():
            Category.objects.get_or_create(
                code=code,
                defaults={"title_fa": title_fa, "description": desc, "icon": icon},
            )

class NewsItem(models.Model):
    id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=300)
    body = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="news")
    view_counter = models.PositiveIntegerField(default=0)
    slug = models.SlugField(max_length=380, unique=True, blank=True)
    published_at = models.DateTimeField(default=timezone.now)

    # Source info (Fars)
    source_name = models.CharField(max_length=64, default="خبرگزاری فارس")
    source_url = models.URLField(blank=True)
    external_id = models.CharField(max_length=128, blank=True, help_text="e.g. Telegram post id")

    image = models.ImageField(upload_to="news_images/", blank=True, null=True)
    # If you don't want to download images (e.g., for 10k+ items), store the remote URL.
    image_url = models.URLField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "-id"]

    def __str__(self):
        return self.title

    @property
    def news_class(self):
        # For assignment naming
        return self.category.code

    @property
    def short_body(self):
        text = self.body.strip().replace("\n", " ")
        return (text[:160] + "…") if len(text) > 160 else text

    def _generate_slug(self):
        base = slugify(self.title, allow_unicode=False)
        if not base:
            base = uuid.uuid4().hex[:12]
        candidate = base
        i = 1
        while NewsItem.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
            i += 1
            candidate = f"{base}-{i}"
        return candidate

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._generate_slug()
        super().save(*args, **kwargs)

class Bookmark(models.Model):
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="bookmarks")
    news = models.ForeignKey(NewsItem, on_delete=models.CASCADE, related_name="bookmarked_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "news")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} -> {self.news_id}"


class ViewEvent(models.Model):

    news = models.ForeignKey(NewsItem, on_delete=models.CASCADE, related_name="view_events")
    user = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="view_events")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["news", "created_at"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"view({self.news_id}) @ {self.created_at}"

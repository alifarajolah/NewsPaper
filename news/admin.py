from django.contrib import admin
from .models import Category, NewsItem, Bookmark

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "title_fa", "icon")
    search_fields = ("code", "title_fa")

@admin.register(NewsItem)
class NewsItemAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "view_counter", "published_at", "source_name")
    list_filter = ("category", "source_name")
    search_fields = ("title", "body", "source_url", "external_id")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "published_at"

@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ("user", "news", "created_at")
    search_fields = ("user__username", "news__title")
    list_filter = ("created_at",)

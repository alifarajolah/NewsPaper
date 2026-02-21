from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from django.db import models
from django.db.models import F, Q, Count
from django.db.models.functions import TruncDate
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .models import NewsItem, Category, Bookmark, ViewEvent
from .forms import NewsItemForm, SearchForm
from .utils import multi_aspect_queryset, score_news_items
from .importers.telegram_fars import fetch_telegram_posts, import_posts, TELEGRAM_CHANNEL_URLS


def landing(request):
    if request.user.is_authenticated:
        return redirect("feed")
    return render(request, "landing.html")


@login_required
def feed(request):
    Category.bootstrap_defaults()
    profile = request.user.profile
    if profile.interests.count() == 0:
        return redirect("onboarding")

    categories = profile.interests.all()
    grouped = []
    for cat in categories:
        items = (
            NewsItem.objects.filter(category=cat)
            .select_related("category")
            .order_by("-view_counter", "-published_at")[:12]
        )
        grouped.append((cat, items))

    bookmarked_ids = set(
        Bookmark.objects.filter(user=request.user).values_list("news_id", flat=True)
    )

    return render(
        request,
        "news/feed.html",
        {
            "grouped": grouped,
            "bookmarked_ids": bookmarked_ids,
            "poll_interval_ms": 3000,
        },
    )


@login_required
def news_detail(request, slug):
    item = get_object_or_404(NewsItem.objects.select_related("category"), slug=slug)

    # Increase view counter atomically (and touch updated_at for Live Updates)
    NewsItem.objects.filter(pk=item.pk).update(
        view_counter=F("view_counter") + 1,
        updated_at=timezone.now(),
    )
    item.refresh_from_db()

    # View log for analytics/trending
    ViewEvent.objects.create(news=item, user=request.user)

    is_bookmarked = Bookmark.objects.filter(user=request.user, news=item).exists()

    return render(request, "news/detail.html", {"item": item, "is_bookmarked": is_bookmarked})


@login_required
def search_view(request):
    Category.bootstrap_defaults()
    form = SearchForm(request.GET or None)
    q = ""
    category = None
    sort = "smart"
    results = []
    scored = []

    if form.is_valid():
        q = form.cleaned_data.get("q") or ""
        category = form.cleaned_data.get("category")
        sort = form.cleaned_data.get("sort") or "smart"

        qs = multi_aspect_queryset(
            NewsItem.objects.all().select_related("category"), q=q, category=category
        )
        items = list(qs[:250])

        if sort == "recent":
            results = sorted(items, key=lambda x: x.published_at, reverse=True)
        elif sort == "popular":
            results = sorted(items, key=lambda x: x.view_counter, reverse=True)
        elif sort == "relevance":
            scored = score_news_items(items, q=q, user=None)
            results = [r["item"] for r in scored]
        else:
            scored = score_news_items(items, q=q, user=request.user)
            results = [r["item"] for r in scored]

    bookmarked_ids = set(
        Bookmark.objects.filter(user=request.user).values_list("news_id", flat=True)
    )

    return render(
        request,
        "news/search.html",
        {
            "form": form,
            "query": q,
            "results": results,
            "scored": scored,
            "bookmarked_ids": bookmarked_ids,
            "sort": sort,
        },
    )


@login_required
def dashboard(request):
    Category.bootstrap_defaults()

    categories = Category.objects.all()
    top_by_cat = []
    for cat in categories:
        top = NewsItem.objects.filter(category=cat).order_by("-view_counter")[:5]
        top_by_cat.append((cat, top))

    total_news = NewsItem.objects.count()
    total_views = NewsItem.objects.aggregate(total=models.Sum("view_counter")).get("total") or 0

    dist = list(
        NewsItem.objects.values("category__title_fa")
        .annotate(v=models.Sum("view_counter"))
        .order_by("-v")
    )
    chart_labels = [d["category__title_fa"] for d in dist]
    chart_values = [d["v"] for d in dist]

    now = timezone.now()
    since_24h = now - timedelta(hours=24)
    trending = (
        NewsItem.objects
        .annotate(views_24h=Count("view_events", filter=Q(view_events__created_at__gte=since_24h)))
        .order_by("-views_24h", "-view_counter", "-published_at")[:12]
    )


    since_7d = now - timedelta(days=6)
    by_day = (
        ViewEvent.objects.filter(created_at__gte=since_7d)
        .annotate(d=TruncDate("created_at"))
        .values("d")
        .annotate(c=Count("id"))
        .order_by("d")
    )
    views_by_day_labels = [str(x["d"]) for x in by_day]
    views_by_day_values = [int(x["c"]) for x in by_day]


    return render(
        request,
        "news/dashboard.html",
        {
            "top_by_cat": top_by_cat,
            "total_news": total_news,
            "total_views": total_views,
            "chart_labels": chart_labels,
            "chart_values": chart_values,
            "trending": trending,
            "views_by_day_labels": views_by_day_labels,
            "views_by_day_values": views_by_day_values,
        },
    )


def staff_required(view):
    return user_passes_test(
        lambda u: u.is_authenticated and u.is_staff, login_url="login"
    )(view)


@staff_required
def admin_panel_list(request):
    Category.bootstrap_defaults()
    items = (
        NewsItem.objects.select_related("category")
        .order_by("-published_at")[:200]
    )
    return render(request, "admin_panel/list.html", {"items": items})


@staff_required
def admin_panel_create(request):
    Category.bootstrap_defaults()
    form = NewsItemForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "خبر جدید اضافه شد ✅")
            return redirect("admin_panel_list")
        messages.error(request, "خطا در ذخیره‌سازی. فیلدها را بررسی کنید.")
    return render(request, "admin_panel/form.html", {"form": form, "mode": "create"})


@staff_required
def admin_panel_edit(request, pk):
    item = get_object_or_404(NewsItem, pk=pk)
    form = NewsItemForm(request.POST or None, request.FILES or None, instance=item)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "تغییرات ذخیره شد ✨")
            return redirect("admin_panel_list")
        messages.error(request, "خطا در ذخیره‌سازی. فیلدها را بررسی کنید.")
    return render(
        request, "admin_panel/form.html", {"form": form, "mode": "edit", "item": item}
    )


@staff_required
def admin_panel_delete(request, pk):
    item = get_object_or_404(NewsItem, pk=pk)
    if request.method == "POST":
        item.delete()
        messages.success(request, "خبر حذف شد 🗑️")
        return redirect("admin_panel_list")
    return render(request, "admin_panel/delete_confirm.html", {"item": item})


@staff_required
def admin_panel_import_fars(request):
    """Import latest posts from Fars Telegram pages."""
    limit = int(request.GET.get("limit", "20") or 20)
    created_total = 0
    errors = []
    for url in TELEGRAM_CHANNEL_URLS:
        try:
            posts = fetch_telegram_posts(url, limit=limit)
            created = import_posts(posts, download_images=True)
            created_total += created
        except Exception as e:
            errors.append(str(e))

    if created_total:
        messages.success(request, f"{created_total} خبر جدید ایمپورت شد ✅")
    if errors:
        messages.warning(request, "برخی منابع ایمپورت نشدند: " + " | ".join(errors[:2]))

    return redirect("admin_panel_list")


@login_required
def api_feed_updates(request):
    """Return minimal JSON for live updates (polling)."""
    profile = request.user.profile
    cats = profile.interests.all()

    since = request.GET.get("since")
    qs = NewsItem.objects.filter(category__in=cats)
    if since:
        try:
            dt = datetime.fromisoformat(since.replace("Z", ""))
            if timezone.is_naive(dt):
                dt = timezone.make_aware(dt)
            qs = qs.filter(updated_at__gte=dt)
        except Exception:
            pass

    data = []
    for cat in cats:
        items = qs.filter(category=cat).order_by("-view_counter", "-published_at")[:12]
        for it in items:
            data.append(
                {
                    "id": it.id,
                    "slug": it.slug,
                    "title": it.title,
                    "view_counter": it.view_counter,
                    "category": cat.code,
                    "updated_at": it.updated_at.isoformat(),
                }
            )

    return JsonResponse({"server_time": timezone.now().isoformat(), "items": data})


@login_required
def api_toggle_bookmark(request, pk):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Method not allowed"}, status=405)

    item = get_object_or_404(NewsItem, pk=pk)
    existing = Bookmark.objects.filter(user=request.user, news=item)
    if existing.exists():
        existing.delete()
        return JsonResponse({"ok": True, "bookmarked": False})
    Bookmark.objects.create(user=request.user, news=item)
    return JsonResponse({"ok": True, "bookmarked": True})


@login_required
def api_ticker(request):
    profile = request.user.profile
    cats = profile.interests.all()
    qs = NewsItem.objects.filter(category__in=cats).select_related("category").order_by("-view_counter", "-published_at")[:14]
    items = [
        {
            "id": it.id,
            "title": it.title,
            "url": f"/news/{it.slug}/",
            "cat": it.category.title_fa,
            "views": it.view_counter,
        }
        for it in qs
    ]
    return JsonResponse({"items": items})


@login_required
def api_trending(request):
    profile = request.user.profile
    cats = profile.interests.all()

    now = timezone.now()
    since = now - timedelta(hours=24)

    qs = (
        NewsItem.objects.filter(category__in=cats)
        .select_related("category")
        .annotate(v24=Count("view_events", filter=Q(view_events__created_at__gte=since)))
        .order_by("-v24", "-view_counter", "-published_at")[:10]
    )

    items = []
    for it in qs:
        # small composite score for UI (purely presentational)
        score = int(it.v24 * 10 + min(it.view_counter, 9999) / 50)
        items.append({
            "id": it.id,
            "title": it.title,
            "url": f"/news/{it.slug}/",
            "cat": it.category.title_fa,
            "score": score,
        })
    return JsonResponse({"items": items})

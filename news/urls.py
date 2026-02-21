from django.urls import path
from . import views

urlpatterns = [
    path("feed/", views.feed, name="feed"),
    path("search/", views.search_view, name="search"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("news/<slug:slug>/", views.news_detail, name="news_detail"),

    # Custom admin panel (staff only)
    path("admin-panel/", views.admin_panel_list, name="admin_panel_list"),
    path("admin-panel/create/", views.admin_panel_create, name="admin_panel_create"),
    path("admin-panel/<int:pk>/edit/", views.admin_panel_edit, name="admin_panel_edit"),
    path("admin-panel/<int:pk>/delete/", views.admin_panel_delete, name="admin_panel_delete"),
    path("admin-panel/import-fars/", views.admin_panel_import_fars, name="admin_panel_import_fars"),

    # APIs
    path("api/feed/updates/", views.api_feed_updates, name="api_feed_updates"),
    path("api/news/<int:pk>/bookmark/", views.api_toggle_bookmark, name="api_toggle_bookmark"),
    path("api/ticker/", views.api_ticker, name="api_ticker"),
    path("api/trending/", views.api_trending, name="api_trending"),
]

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from news import views as news_views

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", news_views.landing, name="landing"),
    path("accounts/", include("accounts.urls")),
    path("", include("news.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

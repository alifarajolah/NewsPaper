from django.conf import settings
from django.db import models

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    interests = models.ManyToManyField("news.Category", blank=True, related_name="interested_users")
    theme = models.CharField(max_length=16, default="dark", choices=[("dark","Dark"),("light","Light"),("system","System")])
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile({self.user.username})"

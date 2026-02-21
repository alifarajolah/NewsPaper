import uuid

from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse

SERVER_BOOT_ID = uuid.uuid4().hex


class ForceReLoginOnServerRestartMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        user = getattr(request, "user", None)
        if getattr(user, "is_authenticated", False):
            if request.session.get("_server_boot_id") != SERVER_BOOT_ID:
                logout(request)
                try:
                    request.session.flush()
                except Exception:
                    pass
                login_url = reverse("login")
                nxt = request.get_full_path()
                return redirect(f"{login_url}?next={nxt}")

        return self.get_response(request)

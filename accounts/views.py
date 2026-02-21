from django.contrib import messages
from django.contrib.auth import login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_http_methods

from .forms import RegisterForm, LoginForm, InterestsForm
from news.models import Category

def register_view(request):
    if request.user.is_authenticated:
        return redirect("feed")

    form = RegisterForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "ثبت‌نام با موفقیت انجام شد ✅")
            return redirect("onboarding")
        else:
            messages.error(request, "اطلاعات وارد شده صحیح نیست. دوباره تلاش کنید.")
    return render(request, "accounts/register.html", {"form": form})

class FancyLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):

        response = super().form_valid(form)
        try:
            from .middleware import SERVER_BOOT_ID
            self.request.session["_server_boot_id"] = SERVER_BOOT_ID
            self.request.session.modified = True
        except Exception:
            # Fail-safe: do not block login if middleware is missing.
            pass
        return response


@require_http_methods(["GET", "POST"])
def logout_view(request):

    auth_logout(request)
    try:
        request.session.flush()
    except Exception:
        pass
    return redirect("landing")

@login_required
def onboarding_view(request):

    if not Category.objects.exists():
        Category.bootstrap_defaults()

    profile = request.user.profile
    selected_ids = set(profile.interests.values_list("id", flat=True))
    form = InterestsForm(request.POST or None, initial={"interests": profile.interests.all()})
    if request.method == "POST":
        if form.is_valid():
            interests = form.cleaned_data["interests"]
            profile.interests.set(interests)
            messages.success(request, "علاقه‌مندی‌ها ذخیره شد")
            return redirect("feed")
        else:
            messages.error(request, "حداقل یک دسته را انتخاب کنید.")
    return render(request, "accounts/onboarding.html", {
        "form": form,
        "categories": Category.objects.all(),
        "selected_ids": selected_ids,
    })

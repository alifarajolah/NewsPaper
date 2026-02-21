from .models import Category

def nav_context(request):
    try:
        cats = Category.objects.all()
    except Exception:
        cats = []
    user_interests = []
    if request.user.is_authenticated and hasattr(request.user, "profile"):
        user_interests = list(request.user.profile.interests.values_list("code", flat=True))
    return {
        "NAV_CATEGORIES": cats,
        "USER_INTEREST_CODES": user_interests,
    }

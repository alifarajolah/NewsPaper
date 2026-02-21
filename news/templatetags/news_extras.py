from django import template
from django.templatetags.static import static

register = template.Library()

@register.simple_tag
def category_placeholder(category_code: str):
    code = (category_code or "").lower()
    return static(f"img/cat_{code}.jpg")

@register.filter
def reading_time(text: str):

    if not text:
        return 1
    words = len(str(text).split())
    minutes = max(1, round(words / 180))
    return minutes

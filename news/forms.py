from django import forms
from .models import NewsItem, Category

class NewsItemForm(forms.ModelForm):
    class Meta:
        model = NewsItem
        fields = ["title", "body", "category", "view_counter", "image", "image_url", "source_name", "source_url", "published_at"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "عنوان خبر"}),
            "body": forms.Textarea(attrs={"rows": 10, "placeholder": "متن کامل خبر"}),
            "source_url": forms.URLInput(attrs={"placeholder": "لینک منبع (اختیاری)"}),
            "image_url": forms.URLInput(attrs={"placeholder": "لینک عکس (اختیاری)"}),
            "published_at": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }

class SearchForm(forms.Form):
    q = forms.CharField(required=False, label="جستجو", widget=forms.TextInput(attrs={"placeholder": "مثلاً: طلا، فوتبال، هوش مصنوعی..." }))
    category = forms.ModelChoiceField(queryset=Category.objects.all(), required=False, label="دسته")
    sort = forms.ChoiceField(
        required=False,
        choices=[
            ("smart", "Smart (Multi-Aspect)"),
            ("relevance", "بیشترین ارتباط"),
            ("popular", "محبوب‌ترین"),
            ("recent", "جدیدترین"),
        ],
        initial="smart",
        label="مرتب‌سازی",
    )

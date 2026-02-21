import math
import re
from datetime import timedelta
from django.utils import timezone
from django.db.models import Q

TOKEN_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)

def tokenize(text: str):
    if not text:
        return []
    return [t.lower() for t in TOKEN_RE.findall(text)]

def _count_term(haystack: str, needle: str):
    if not haystack or not needle:
        return 0
    return haystack.lower().count(needle.lower())

def multi_aspect_queryset(base_qs, q: str | None = None, category=None):
    if category:
        base_qs = base_qs.filter(category=category)
    if q:
        terms = tokenize(q)
        if terms:
            cond = Q()
            for t in terms:
                cond |= Q(title__icontains=t) | Q(body__icontains=t)
            base_qs = base_qs.filter(cond)
    return base_qs

def score_news_items(items, q: str, user=None):
    now = timezone.now()
    terms = tokenize(q)

    raw = []
    for it in items:
        title = it.title or ""
        body = it.body or ""
        # Text relevance
        text_score = 0.0
        if terms:
            for t in terms:
                text_score += 3.0 * _count_term(title, t) + 1.0 * _count_term(body, t)
        else:
            # If query empty: prefer general ranking
            text_score = 1.0


        pop_score = math.log(1.0 + float(it.view_counter))


        age = now - (it.published_at or now)
        age_hours = max(age.total_seconds() / 3600.0, 0.0)
        rec_score = math.exp(-age_hours / (24.0 * 7.0))


        interest_score = 0.0
        if user and getattr(user, "is_authenticated", False) and hasattr(user, "profile"):
            interest_codes = set(user.profile.interests.values_list("code", flat=True))
            if it.category and it.category.code in interest_codes:
                interest_score = 1.0

        raw.append({
            "item": it,
            "text": text_score,
            "pop": pop_score,
            "rec": rec_score,
            "interest": interest_score,
        })

    def _norm(key):
        vals = [r[key] for r in raw]
        if not vals:
            return
        mn, mx = min(vals), max(vals)
        if mx - mn < 1e-9:
            for r in raw:
                r[key+"_n"] = 0.0
        else:
            for r in raw:
                r[key+"_n"] = (r[key] - mn) / (mx - mn)

    for k in ("text","pop","rec","interest"):
        _norm(k)

    for r in raw:
        # Multi-aspect weights
        r["score"] = (
            0.58 * r["text_n"] +
            0.22 * r["pop_n"] +
            0.15 * r["rec_n"] +
            0.05 * r["interest_n"]
        )
        r["breakdown"] = {
            "relevance": round(r["text_n"], 3),
            "popularity": round(r["pop_n"], 3),
            "recency": round(r["rec_n"], 3),
            "interest": round(r["interest_n"], 3),
        }

    raw.sort(key=lambda x: x["score"], reverse=True)
    return raw

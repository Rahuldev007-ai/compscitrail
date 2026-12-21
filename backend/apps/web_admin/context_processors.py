"""Context processor exposing dynamic SiteSettings with 60s caching."""

from django.core.cache import cache
from .models import SiteSetting

SITE_SETTINGS_CACHE_KEY = "compscitrail_site_settings"

DEFAULT_SITE_SETTINGS = {
    "announcement_enabled": True,
    "announcement_text": "Free for every learner | New topics added every week",
    "announcement_link": "/curriculum/",
    "hero_heading": "Redefining how you learn computing science",
    "hero_subtext": "A quiet, structured workspace for mastering algorithms, data structures, systems, and software craft — one focused topic at a time.",
    "hero_primary_cta": "Start learning",
    "hero_secondary_cta": "Browse curriculum",
    "contact_email": "hello@compscitrail.org",
    "contact_hours": "Mon – Fri, 09:00 – 17:00 UTC",
    "contact_location": "Remote & Distributed",
    "footer_blurb": "A calm, structured Computing Science toolkit designed for clarity, depth, and steady progress.",
    "seo_title": "CompSciTrail — Computing Science Toolkit",
    "seo_description": "Structured tracks, editorial guides, curated resources, and learner progress.",
    "maintenance_mode": False,
}


def site_settings_context(request):
    """Return merged SiteSettings from cache (60s TTL)."""
    cached = cache.get(SITE_SETTINGS_CACHE_KEY)
    if cached is None:
        merged = dict(DEFAULT_SITE_SETTINGS)
        try:
            for item in SiteSetting.objects.all():
                val = item.value
                if isinstance(val, dict) and "value" in val and len(val) == 1:
                    merged[item.key] = val["value"]
                else:
                    merged[item.key] = val
        except Exception:
            pass
        cache.set(SITE_SETTINGS_CACHE_KEY, merged, 60)
        cached = merged
    return {"site_settings": cached}

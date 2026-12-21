"""Middleware to record public PageViews cleanly without blocking."""

import re
from .models import PageView

SKIP_PREFIXES = ("/api/", "/static/", "/web-admin/", "/admin/", "/favicon")
BOT_RE = re.compile(r"(bot|crawl|spider|slurp|curl|wget|python-requests|headless)", re.I)


def _detect_device_and_browser(ua: str):
    ua_l = ua.lower()
    if "ipad" in ua_l or "tablet" in ua_l:
        device = "tablet"
    elif "mobile" in ua_l or ("android" in ua_l and "mobile" in ua_l) or "iphone" in ua_l:
        device = "mobile"
    else:
        device = "desktop"

    if "edg" in ua_l:
        browser = "Edge"
    elif "chrome" in ua_l and "chromium" not in ua_l:
        browser = "Chrome"
    elif "firefox" in ua_l:
        browser = "Firefox"
    elif "safari" in ua_l and "chrome" not in ua_l:
        browser = "Safari"
    else:
        browser = "Other"
    return device, browser


class AnalyticsTrackingMiddleware:
    """Record PageView for public GET requests."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        try:
            if request.method != "GET" or response.status_code >= 400:
                return response
            path = request.path or "/"
            if any(path.startswith(prefix) for prefix in SKIP_PREFIXES):
                return response
            user = getattr(request, "user", None)
            if user and user.is_authenticated and user.is_staff:
                return response
            ua = request.META.get("HTTP_USER_AGENT", "")
            if ua and BOT_RE.search(ua):
                return response

            device, browser = _detect_device_and_browser(ua)
            session_key = ""
            if hasattr(request, "session"):
                if not request.session.session_key:
                    request.session.save()
                session_key = request.session.session_key or ""

            PageView.objects.create(
                path=path[:255],
                title="",
                session_key=session_key[:64],
                user=user if (user and user.is_authenticated) else None,
                referrer=request.META.get("HTTP_REFERER", "")[:500],
                device_type=device,
                browser=browser,
            )
        except Exception:
            # Never break public responses due to analytics logging
            pass

        return response

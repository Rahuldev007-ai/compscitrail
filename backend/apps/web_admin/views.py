import csv
import time
from datetime import timedelta

import django
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.db.models import Avg, Count, Q
from django.db.models.functions import ExtractHour, ExtractWeekDay, TruncDay, TruncHour
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import decorators, permissions, response, status, views, viewsets

from apps.curriculum.models import Topic, Track
from apps.curriculum.serializers import TopicSerializer, TrackSerializer
from apps.pages.models import ContactMessage, FAQ, Guide, GuideCategory, Resource
from apps.pages.serializers import (
    ContactMessageSerializer,
    FAQSerializer,
    GuideCategorySerializer,
    GuideSerializer,
    ResourceSerializer,
)
from apps.public_site.models import Announcement
from apps.public_site.serializers import AnnouncementSerializer
from .context_processors import DEFAULT_SITE_SETTINGS, SITE_SETTINGS_CACHE_KEY
from .models import ActivityLog, Event, Notification, PageView, SiteSetting
from .serializers import (
    ActivityLogSerializer,
    AdminUserSerializer,
    NotificationSerializer,
    SiteSettingSerializer,
)

User = get_user_model()


def _log_admin_action(request, action, target_type="", target_id="", summary=""):
    ActivityLog.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        summary=summary,
        ip=request.META.get("REMOTE_ADDR"),
    )


# ---------------------------------------------------------------------------
# Template Views (Luxury Admin Shell)
# ---------------------------------------------------------------------------

def web_admin_dashboard_view(request):
    return render(request, "web_admin/dashboard.html", {"active_admin": "overview"})


def web_admin_analytics_view(request):
    return render(request, "web_admin/analytics.html", {"active_admin": "analytics"})


def web_admin_users_view(request):
    return render(request, "web_admin/users.html", {"active_admin": "users"})


def web_admin_curriculum_view(request):
    return render(request, "web_admin/curriculum.html", {"active_admin": "curriculum"})


def web_admin_content_view(request):
    tabs = [
        {"key": "guides", "label": "Guides"},
        {"key": "resources", "label": "Resources"},
        {"key": "faqs", "label": "FAQs"},
        {"key": "announcements", "label": "Announcements"},
        {"key": "pages", "label": "Pages"},
    ]
    categories = list(GuideCategory.objects.values("id", "name", "slug"))
    return render(
        request,
        "web_admin/content.html",
        {"active_admin": "guides", "tabs": tabs, "categories": categories},
    )


def web_admin_messages_view(request):
    return render(
        request,
        "web_admin/messages.html",
        {"active_admin": "messages", "subjects": ContactMessage.SUBJECT_CHOICES},
    )


def web_admin_settings_view(request):
    return render(request, "web_admin/settings.html", {"active_admin": "settings"})


def web_admin_activity_view(request):
    return render(request, "web_admin/activity.html", {"active_admin": "activity"})


# ---------------------------------------------------------------------------
# Legacy / Compatibility API Endpoints
# ---------------------------------------------------------------------------

class WebAdminOverviewView(views.APIView):
    """Staff-only overview counts (preserved for backward compatibility)."""

    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        return response.Response(
            {
                "users_count": User.objects.count(),
                "announcements_count": Announcement.objects.count(),
                "tracks_count": Track.objects.count(),
                "topics_count": Topic.objects.count(),
            }
        )


class WebAdminUsersView(viewsets.ModelViewSet):
    """Staff-only user management ViewSet with filters and actions."""

    serializer_class = AdminUserSerializer
    permission_classes = (permissions.IsAdminUser,)

    def get_queryset(self):
        qs = User.objects.order_by("-date_joined", "id")
        q = self.request.query_params.get("q", "").strip()
        role = self.request.query_params.get("role", "").strip()
        active = self.request.query_params.get("active", "").strip()

        if q:
            qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q))
        if role == "staff":
            qs = qs.filter(is_staff=True)
        elif role == "learner":
            qs = qs.filter(is_staff=False)
        if active in ("true", "1"):
            qs = qs.filter(is_active=True)
        elif active in ("false", "0"):
            qs = qs.filter(is_active=False)
        return qs

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return response.Response({"results": serializer.data})

    @decorators.action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        target = self.get_object()
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        _log_admin_action(
            request,
            "user.toggle_active",
            "User",
            target.pk,
            f"Set {target.username} active={target.is_active}",
        )
        return response.Response(self.get_serializer(target).data)

    @decorators.action(detail=True, methods=["post"])
    def toggle_staff(self, request, pk=None):
        target = self.get_object()
        target.is_staff = not target.is_staff
        target.save(update_fields=["is_staff"])
        _log_admin_action(
            request,
            "user.toggle_staff",
            "User",
            target.pk,
            f"Set {target.username} is_staff={target.is_staff}",
        )
        return response.Response(self.get_serializer(target).data)


# ---------------------------------------------------------------------------
# Analytics & Real-Time Stats APIs (/api/web-admin/stats/ & /live/)
# ---------------------------------------------------------------------------

class StatsOverviewView(views.APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        cached = cache.get("admin_stats_overview")
        if cached:
            return response.Response(cached)

        t0 = time.perf_counter()
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        yesterday_start = today_start - timedelta(days=1)
        five_min_ago = now - timedelta(minutes=5)
        seven_days_ago = today_start - timedelta(days=6)

        views_today = PageView.objects.filter(created_at__gte=today_start).count()
        views_yesterday = PageView.objects.filter(
            created_at__gte=yesterday_start, created_at__lt=today_start
        ).count()
        visitors_today = (
            PageView.objects.filter(created_at__gte=today_start)
            .exclude(session_key="")
            .values("session_key")
            .distinct()
            .count()
        )
        active_now = (
            PageView.objects.filter(created_at__gte=five_min_ago)
            .exclude(session_key="")
            .values("session_key")
            .distinct()
            .count()
        )
        new_users_7d = User.objects.filter(date_joined__gte=seven_days_ago).count()
        unread_messages = ContactMessage.objects.filter(is_resolved=False).count()
        avg_duration = (
            PageView.objects.filter(duration_ms__gt=0).aggregate(avg=Avg("duration_ms"))["avg"] or 0
        )

        # 7-day sparkline
        daily = (
            PageView.objects.filter(created_at__gte=seven_days_ago)
            .annotate(day=TruncDay("created_at"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")
        )
        sparkline = [row["count"] for row in daily]

        top_pages = list(
            PageView.objects.values("path").annotate(views=Count("id")).order_by("-views")[:6]
        )
        devices = list(
            PageView.objects.values("device_type").annotate(count=Count("id")).order_by("-count")
        )

        # Hour x Weekday heatmap (last 30 days)
        thirty_days_ago = now - timedelta(days=30)
        heat_qs = (
            PageView.objects.filter(created_at__gte=thirty_days_ago)
            .annotate(wd=ExtractWeekDay("created_at"), hr=ExtractHour("created_at"))
            .values("wd", "hr")
            .annotate(count=Count("id"))
        )
        heatmap = [{"weekday": r["wd"], "hour": r["hr"], "count": r["count"]} for r in heat_qs]

        # DB check
        db_ok = True
        try:
            with connection.cursor() as cur:
                cur.execute("SELECT 1")
        except Exception:
            db_ok = False

        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        pct_change = (
            round(((views_today - views_yesterday) / views_yesterday) * 100, 1)
            if views_yesterday
            else (100.0 if views_today else 0.0)
        )

        payload = {
            "kpis": {
                "visitors_today": visitors_today,
                "views_today": views_today,
                "views_change_pct": pct_change,
                "active_now": active_now,
                "new_users": new_users_7d,
                "unread_messages": unread_messages,
                "avg_session_sec": round(avg_duration / 1000, 1),
                "sparkline": sparkline,
            },
            "top_pages": top_pages,
            "devices": devices,
            "heatmap": heatmap,
            "system": {
                "db_ok": db_ok,
                "latency_ms": latency_ms,
                "server_time": now.isoformat(),
                "django_version": django.get_version(),
            },
        }
        cache.set("admin_stats_overview", payload, 15)
        return response.Response(payload)


class StatsTrafficView(views.APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        rng = request.query_params.get("range", "7d")
        now = timezone.now()
        if rng == "today":
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            trunc_fn = TruncHour("created_at")
        elif rng == "30d":
            start = now - timedelta(days=30)
            trunc_fn = TruncDay("created_at")
        elif rng == "12m":
            start = now - timedelta(days=365)
            trunc_fn = TruncDay("created_at")
        else:
            start = now - timedelta(days=7)
            trunc_fn = TruncDay("created_at")

        rows = (
            PageView.objects.filter(created_at__gte=start)
            .annotate(bucket=trunc_fn)
            .values("bucket")
            .annotate(
                views=Count("id"),
                visitors=Count("session_key", distinct=True),
            )
            .order_by("bucket")
        )
        series = [
            {
                "label": r["bucket"].strftime("%Y-%m-%d %H:%M" if rng == "today" else "%b %d"),
                "views": r["views"],
                "visitors": r["visitors"],
            }
            for r in rows
            if r["bucket"]
        ]
        referrers = list(
            PageView.objects.filter(created_at__gte=start)
            .exclude(referrer="")
            .values("referrer")
            .annotate(count=Count("id"))
            .order_by("-count")[:8]
        )
        return response.Response({"range": rng, "series": series, "referrers": referrers})


class StatsAudienceView(views.APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        devices = list(PageView.objects.values("device_type").annotate(count=Count("id")).order_by("-count"))
        browsers = list(PageView.objects.values("browser").annotate(count=Count("id")).order_by("-count"))
        authed_views = PageView.objects.filter(user__isnull=False).count()
        guest_views = PageView.objects.filter(user__isnull=True).count()
        return response.Response(
            {
                "devices": devices,
                "browsers": browsers,
                "user_split": {"authenticated": authed_views, "guest": guest_views},
            }
        )


class StatsContentView(views.APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        guide_views = list(
            PageView.objects.filter(path__startswith="/guides/")
            .values("path")
            .annotate(views=Count("id"))
            .order_by("-views")[:6]
        )
        search_events = list(
            Event.objects.filter(name="search")
            .values("meta")
            .order_by("-created_at")[:20]
        )
        funnel = {
            "home": PageView.objects.filter(path="/").count(),
            "curriculum": PageView.objects.filter(path="/curriculum/").count(),
            "guides": PageView.objects.filter(path__startswith="/guides/").count(),
            "panel": PageView.objects.filter(path__startswith="/panel/").count(),
        }
        return response.Response(
            {
                "top_guides": guide_views,
                "search_events": search_events,
                "funnel": funnel,
                "counts": {
                    "guides": Guide.objects.count(),
                    "resources": Resource.objects.count(),
                    "faqs": FAQ.objects.count(),
                    "announcements": Announcement.objects.count(),
                },
            }
        )


class StatsLearningView(views.APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        tracks = [
            {"title": t.title, "topics": t.topics.count()}
            for t in Track.objects.prefetch_related("topics").all()
        ]
        signups = list(
            User.objects.annotate(day=TruncDay("date_joined"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")[:30]
        )
        return response.Response(
            {
                "tracks": tracks,
                "signups": [
                    {"label": s["day"].strftime("%b %d"), "count": s["count"]}
                    for s in signups
                    if s["day"]
                ],
            }
        )


class LiveFeedView(views.APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        since_str = request.query_params.get("since")
        since_dt = parse_datetime(since_str) if since_str else None

        act_qs = ActivityLog.objects.select_related("actor")
        pv_qs = PageView.objects.all()
        if since_dt:
            act_qs = act_qs.filter(created_at__gt=since_dt)
            pv_qs = pv_qs.filter(created_at__gt=since_dt)

        activities = ActivityLogSerializer(act_qs[:15], many=True).data
        recent_views = [
            {
                "id": pv.id,
                "path": pv.path,
                "device_type": pv.device_type,
                "created_at": pv.created_at.isoformat(),
            }
            for pv in pv_qs[:10]
        ]
        unread_messages = ContactMessage.objects.filter(is_resolved=False).count()
        unread_notifications = Notification.objects.filter(is_read=False).count()

        return response.Response(
            {
                "server_time": timezone.now().isoformat(),
                "unread_messages": unread_messages,
                "unread_notifications": unread_notifications,
                "activities": activities,
                "recent_views": recent_views,
            }
        )


class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = (permissions.IsAdminUser,)

    @decorators.action(detail=False, methods=["post"])
    def mark_read(self, request):
        Notification.objects.filter(is_read=False).update(is_read=True)
        return response.Response({"status": "ok"})


class SiteSettingAdminView(views.APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        stored = {s.key: s for s in SiteSetting.objects.all()}
        items = []
        for key, default_val in DEFAULT_SITE_SETTINGS.items():
            if key in stored:
                val = stored[key].value
                if isinstance(val, dict) and "value" in val and len(val) == 1:
                    val = val["value"]
                items.append({"key": key, "value": val, "group": stored[key].group})
            else:
                group = "general"
                if key.startswith("hero_"):
                    group = "hero"
                elif key.startswith("contact_"):
                    group = "contact"
                elif key.startswith("footer_"):
                    group = "footer"
                elif key.startswith("seo_"):
                    group = "seo"
                items.append({"key": key, "value": default_val, "group": group})
        return response.Response({"results": items})

    def patch(self, request):
        updates = request.data.get("settings", request.data)
        if isinstance(updates, dict):
            for key, val in updates.items():
                group = "general"
                if key.startswith("hero_"):
                    group = "hero"
                elif key.startswith("contact_"):
                    group = "contact"
                elif key.startswith("footer_"):
                    group = "footer"
                elif key.startswith("seo_"):
                    group = "seo"
                SiteSetting.objects.update_or_create(
                    key=key, defaults={"value": {"value": val}, "group": group}
                )
        cache.delete(SITE_SETTINGS_CACHE_KEY)
        _log_admin_action(request, "settings.updated", "SiteSetting", "", "Updated site settings")
        return self.get(request)


class ActivityLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ActivityLogSerializer
    permission_classes = (permissions.IsAdminUser,)

    def get_queryset(self):
        qs = ActivityLog.objects.select_related("actor").all()
        action = self.request.query_params.get("action", "").strip()
        q = self.request.query_params.get("q", "").strip()
        if action:
            qs = qs.filter(action__icontains=action)
        if q:
            qs = qs.filter(Q(summary__icontains=q) | Q(action__icontains=q))
        return qs

    @decorators.action(detail=False, methods=["get"])
    def export_csv(self, request):
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="activity_log.csv"'
        writer = csv.writer(resp)
        writer.writerow(["Time", "Actor", "Action", "Target", "Summary", "IP"])
        for row in self.get_queryset()[:500]:
            writer.writerow([
                row.created_at.isoformat(),
                row.actor.username if row.actor else "system",
                row.action,
                f"{row.target_type}:{row.target_id}",
                row.summary,
                row.ip or "",
            ])
        return resp


# Admin-prefixed CRUD ViewSets (all IsAdminUser)
class AdminTrackViewSet(viewsets.ModelViewSet):
    queryset = Track.objects.prefetch_related("topics").all()
    serializer_class = TrackSerializer
    permission_classes = (permissions.IsAdminUser,)


class AdminTopicViewSet(viewsets.ModelViewSet):
    queryset = Topic.objects.select_related("track").all()
    serializer_class = TopicSerializer
    permission_classes = (permissions.IsAdminUser,)


class AdminAnnouncementViewSet(viewsets.ModelViewSet):
    queryset = Announcement.objects.all()
    serializer_class = AnnouncementSerializer
    permission_classes = (permissions.IsAdminUser,)


class AdminContactMessageViewSet(viewsets.ModelViewSet):
    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer
    permission_classes = (permissions.IsAdminUser,)

    def get_queryset(self):
        qs = ContactMessage.objects.all()
        subj = self.request.query_params.get("subject", "").strip()
        resolved = self.request.query_params.get("resolved", "").strip()
        if subj:
            qs = qs.filter(subject=subj)
        if resolved in ("true", "1"):
            qs = qs.filter(is_resolved=True)
        elif resolved in ("false", "0"):
            qs = qs.filter(is_resolved=False)
        return qs

import json
from collections import OrderedDict

from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from rest_framework import generics, permissions, response, throttling, views, viewsets

from apps.core.permissions import IsAdminOrReadOnly
from apps.curriculum.models import Topic, Track
from apps.public_site.models import Announcement
from .models import ContactMessage, FAQ, Guide, GuideCategory, Resource
from .serializers import (
    ContactMessageSerializer,
    FAQSerializer,
    GuideCategorySerializer,
    GuideSerializer,
    ResourceSerializer,
)

User = get_user_model()


class ContactRateThrottle(throttling.AnonRateThrottle):
    rate = "30/hour"


# ---------------------------------------------------------------------------
# Server-rendered Django Template Views
# ---------------------------------------------------------------------------

def about_view(request):
    stats = {
        "tracks": Track.objects.count(),
        "topics": Topic.objects.count(),
        "learners": User.objects.count(),
    }
    team = [
        {"initials": "AL", "name": "Ada Lin", "role": "Curriculum Lead", "bio": "Designs foundational algorithms and data structures tracks."},
        {"initials": "MK", "name": "Marcus Klein", "role": "Systems Architect", "bio": "Focuses on databases, networks, and practical engineering."},
        {"initials": "SR", "name": "Sana Rao", "role": "Learning Experience", "bio": "Crafts clear, calm editorial guides and exercises."},
    ]
    return render(
        request,
        "pages/about.html",
        {"active_nav": "about", "stats": stats, "team": team},
    )


def contact_view(request):
    return render(
        request,
        "pages/contact.html",
        {"active_nav": "contact", "subjects": ContactMessage.SUBJECT_CHOICES},
    )


def guides_list_view(request):
    category_slug = request.GET.get("category", "").strip()
    query = request.GET.get("q", "").strip()

    qs = Guide.objects.filter(is_published=True, is_deleted=False).select_related("category")
    if category_slug:
        qs = qs.filter(category__slug=category_slug)
    if query:
        qs = qs.filter(Q(title__icontains=query) | Q(excerpt__icontains=query) | Q(body__icontains=query))

    featured = qs.filter(is_featured=True).first() or qs.first()
    grid_qs = qs.exclude(pk=featured.pk) if featured else qs

    paginator = Paginator(grid_qs, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "pages/guides_list.html",
        {
            "active_nav": "guides",
            "featured": featured,
            "page_obj": page_obj,
            "categories": GuideCategory.objects.all(),
            "active_category": category_slug,
            "query": query,
        },
    )


def guide_detail_view(request, slug):
    guide = get_object_or_404(
        Guide.objects.select_related("category"), slug=slug, is_published=True, is_deleted=False
    )
    related = (
        Guide.objects.filter(is_published=True, is_deleted=False)
        .exclude(pk=guide.pk)
        .select_related("category")[:3]
    )
    return render(
        request,
        "pages/guide_detail.html",
        {"active_nav": "guides", "guide": guide, "related_guides": related},
    )


def resources_view(request):
    resources = Resource.objects.filter(is_published=True, is_deleted=False)
    return render(
        request,
        "pages/resources.html",
        {
            "active_nav": "resources",
            "resources": resources,
            "resource_types": Resource.TYPE_CHOICES,
            "levels": Resource.LEVEL_CHOICES,
        },
    )


def roadmap_view(request):
    tracks = list(Track.objects.prefetch_related("topics").all())
    track_items = [
        {
            "title": t.title,
            "slug": t.slug,
            "description": t.description,
            "topics_count": t.topics.count(),
        }
        for t in tracks
    ]
    nodes = [
        {"id": "basics", "step": "01", "title": "Basics", "summary": "Binary, logic, complexity intuition, and problem decomposition."},
        {"id": "programming", "step": "02", "title": "Programming", "summary": "Variables, control flow, functions, recursion, and clean code."},
        {"id": "data-structures", "step": "03", "title": "Data Structures", "summary": "Arrays, linked lists, stacks, queues, trees, and hash maps."},
        {"id": "algorithms", "step": "04", "title": "Algorithms", "summary": "Searching, sorting, graph traversal, and dynamic programming."},
        {"id": "databases", "step": "05", "title": "Databases", "summary": "Relational modeling, SQL queries, indexing, and transactions."},
        {"id": "networks", "step": "06", "title": "Networks", "summary": "TCP/IP, DNS, HTTP semantics, latency, and security basics."},
        {"id": "web", "step": "07", "title": "Web", "summary": "Backend APIs, authentication, templates, and accessibility."},
        {"id": "projects", "step": "08", "title": "Projects", "summary": "Capstone systems combining storage, APIs, and automated tests."},
    ]
    return render(
        request,
        "pages/roadmap.html",
        {
            "active_nav": "roadmap",
            "nodes": nodes,
            "tracks_json": json.dumps(track_items),
        },
    )


def faq_view(request):
    faqs = FAQ.objects.filter(is_published=True, is_deleted=False)
    grouped = OrderedDict((label, []) for _, label in FAQ.GROUP_CHOICES)
    label_map = dict(FAQ.GROUP_CHOICES)
    for item in faqs:
        grouped[label_map.get(item.group, "Learning")].append(item)
    return render(
        request,
        "pages/faq.html",
        {"active_nav": "faq", "grouped_faqs": grouped},
    )


def plans_view(request):
    return render(request, "pages/plans.html", {"active_nav": "plans"})


def announcements_view(request):
    return render(request, "pages/announcements.html", {"active_nav": "announcements"})


def privacy_view(request):
    return render(request, "pages/privacy.html", {"active_nav": "privacy"})


def terms_view(request):
    return render(request, "pages/terms.html", {"active_nav": "terms"})


def search_view(request):
    query = request.GET.get("q", "").strip()
    tracks = Track.objects.none()
    topics = Topic.objects.none()
    guides = Guide.objects.none()
    resources = Resource.objects.none()

    if query:
        tracks = Track.objects.filter(Q(title__icontains=query) | Q(description__icontains=query))
        topics = Topic.objects.filter(Q(title__icontains=query) | Q(summary__icontains=query)).select_related("track")
        guides = Guide.objects.filter(is_published=True).filter(
            Q(title__icontains=query) | Q(excerpt__icontains=query)
        ).select_related("category")
        resources = Resource.objects.filter(Q(title__icontains=query) | Q(description__icontains=query))

    total = tracks.count() + topics.count() + guides.count() + resources.count()
    return render(
        request,
        "pages/search.html",
        {
            "active_nav": "search",
            "query": query,
            "tracks": tracks,
            "topics": topics,
            "guides": guides,
            "resources": resources,
            "total_results": total,
        },
    )


def sitemap_xml_view(request):
    static_names = [
        "home",
        "curriculum",
        "about",
        "contact",
        "guides_list",
        "resources",
        "roadmap",
        "faq",
        "plans",
        "announcements",
        "privacy",
        "terms",
        "search",
    ]
    urls = [request.build_absolute_uri(reverse(name)) for name in static_names]
    for g in Guide.objects.filter(is_published=True):
        urls.append(request.build_absolute_uri(reverse("guide_detail", kwargs={"slug": g.slug})))

    items = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}\n</urlset>'
    return HttpResponse(xml, content_type="application/xml")


def robots_txt_view(request):
    sitemap_url = request.build_absolute_uri(reverse("sitemap_xml"))
    body = f"User-agent: *\nAllow: /\nDisallow: /web-admin/\nSitemap: {sitemap_url}\n"
    return HttpResponse(body, content_type="text/plain")


def custom_404_view(request, exception=None):
    return render(request, "404.html", status=404)


def custom_500_view(request):
    return render(request, "500.html", status=500)


# ---------------------------------------------------------------------------
# DRF API Views (/api/pages/)
# ---------------------------------------------------------------------------

class ContactMessageCreateView(generics.CreateAPIView):
    """Public contact form submission endpoint with throttling."""

    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (ContactRateThrottle,)


class ContactMessageAdminViewSet(viewsets.ModelViewSet):
    """Staff-only management of contact messages."""

    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer
    permission_classes = (permissions.IsAdminUser,)


class GuideCategoryViewSet(viewsets.ModelViewSet):
    queryset = GuideCategory.objects.all()
    serializer_class = GuideCategorySerializer
    permission_classes = (IsAdminOrReadOnly,)


class GuideViewSet(viewsets.ModelViewSet):
    queryset = Guide.objects.filter(is_published=True, is_deleted=False).select_related("category")
    serializer_class = GuideSerializer
    permission_classes = (IsAdminOrReadOnly,)


class ResourceViewSet(viewsets.ModelViewSet):
    queryset = Resource.objects.filter(is_published=True, is_deleted=False)
    serializer_class = ResourceSerializer
    permission_classes = (IsAdminOrReadOnly,)


class FAQViewSet(viewsets.ModelViewSet):
    queryset = FAQ.objects.filter(is_published=True, is_deleted=False)
    serializer_class = FAQSerializer
    permission_classes = (IsAdminOrReadOnly,)


class PublicTrackBeaconView(views.APIView):
    """Public beacon endpoint for track.js duration and interaction events."""

    permission_classes = (permissions.AllowAny,)

    def post(self, request):
        from apps.web_admin.models import Event, PageView
        from apps.web_admin.serializers import TrackBeaconSerializer

        serializer = TrackBeaconSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = request.user if request.user.is_authenticated else None

        if data["kind"] == "duration" and data["duration_ms"] > 0:
            latest = PageView.objects.filter(path=data["path"]).order_by("-created_at").first()
            if latest:
                latest.duration_ms = min(data["duration_ms"], 3600000)
                if data["title"]:
                    latest.title = data["title"][:255]
                latest.save(update_fields=["duration_ms", "title"])
        else:
            Event.objects.create(
                name=data["name"],
                path=data["path"],
                meta=data["meta"],
                user=user,
            )
        return response.Response({"ok": True})

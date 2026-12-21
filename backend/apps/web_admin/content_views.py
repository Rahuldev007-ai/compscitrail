import csv
import io

from django.core.cache import cache
from django.db.models import Q
from django.http import HttpResponse
from django.utils.text import slugify
from rest_framework import decorators, permissions, response, status, views, viewsets

from apps.curriculum.models import Topic, Track
from apps.pages.models import FAQ, Guide, GuideCategory, Resource
from apps.public_site.models import Announcement
from .content_serializers import (
    AdminAnnouncementSerializer,
    AdminFAQSerializer,
    AdminGuideSerializer,
    AdminResourceSerializer,
    AdminTopicSerializer,
    AdminTrackSerializer,
)
from .context_processors import DEFAULT_SITE_SETTINGS, SITE_SETTINGS_CACHE_KEY
from .models import ActivityLog, SiteSetting


def _invalidate_public_caches():
    cache.delete(SITE_SETTINGS_CACHE_KEY)
    cache.delete("admin_stats_overview")


def _log(request, action, target_type, target_id, summary):
    ActivityLog.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        summary=summary,
        ip=request.META.get("REMOTE_ADDR"),
    )


class BaseAdminCRUDViewSet(viewsets.ModelViewSet):
    """Shared admin CRUD behavior: soft delete, restore, duplicate, bulk, 409 version check."""

    permission_classes = (permissions.IsAdminUser,)
    search_fields = ()
    publish_field = "is_published"

    def get_queryset(self):
        qs = super().get_queryset()
        include_deleted = self.request.query_params.get("include_deleted") == "1"
        if not include_deleted and self.action not in ("restore",):
            qs = qs.filter(is_deleted=False)
        q = self.request.query_params.get("q", "").strip()
        if q and self.search_fields:
            cond = Q()
            for f in self.search_fields:
                cond |= Q(**{f"{f}__icontains": q})
            qs = qs.filter(cond)
        ordering = self.request.query_params.get("ordering", "").strip()
        if ordering:
            qs = qs.order_by(ordering)
        return qs

    def perform_create(self, serializer):
        obj = serializer.save(updated_by=self.request.user)
        _invalidate_public_caches()
        _log(self.request, f"{obj.__class__.__name__.lower()}.created", obj.__class__.__name__, obj.pk, f"Created {obj}")

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        client_ver = request.data.get("version")
        if client_ver is not None and int(client_ver) != instance.version:
            who = instance.updated_by.username if instance.updated_by else "another admin"
            return response.Response(
                {
                    "detail": f"This item was changed by {who}. Reload or overwrite?",
                    "updated_by": who,
                    "current_version": instance.version,
                },
                status=status.HTTP_409_CONFLICT,
            )
        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save(updated_by=request.user, version=instance.version + 1)
        _invalidate_public_caches()
        _log(request, f"{obj.__class__.__name__.lower()}.updated", obj.__class__.__name__, obj.pk, f"Updated {obj}")
        return response.Response(self.get_serializer(obj).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_deleted = True
        instance.updated_by = request.user
        instance.save(update_fields=["is_deleted", "updated_by", "updated_at"])
        _invalidate_public_caches()
        _log(request, f"{instance.__class__.__name__.lower()}.deleted", instance.__class__.__name__, instance.pk, f"Deleted {instance}")
        return response.Response({"id": instance.pk, "deleted": True}, status=status.HTTP_200_OK)

    @decorators.action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        instance = self.get_object()
        instance.is_deleted = False
        instance.updated_by = request.user
        instance.save(update_fields=["is_deleted", "updated_by", "updated_at"])
        _invalidate_public_caches()
        _log(request, f"{instance.__class__.__name__.lower()}.restored", instance.__class__.__name__, instance.pk, f"Restored {instance}")
        return response.Response(self.get_serializer(instance).data)

    @decorators.action(detail=False, methods=["post"])
    def bulk(self, request):
        ids = request.data.get("ids", [])
        act = request.data.get("action")
        qs = self.get_queryset().filter(pk__in=ids)
        count = 0
        if act == "publish":
            count = qs.update(**{self.publish_field: True, "updated_by": request.user})
        elif act == "unpublish":
            count = qs.update(**{self.publish_field: False, "updated_by": request.user})
        elif act == "delete":
            count = qs.update(is_deleted=True, updated_by=request.user)
        _invalidate_public_caches()
        _log(request, "bulk." + str(act), self.queryset.model.__name__, ",".join(map(str, ids)), f"Bulk {act} ({count})")
        return response.Response({"updated": count})


class AdminGuideViewSet(BaseAdminCRUDViewSet):
    queryset = Guide.objects.select_related("category", "updated_by").all()
    serializer_class = AdminGuideSerializer
    search_fields = ("title", "excerpt", "slug")

    def get_queryset(self):
        qs = super().get_queryset()
        st = self.request.query_params.get("status", "").strip()
        cat = self.request.query_params.get("category", "").strip()
        if st:
            qs = qs.filter(status=st)
        if cat:
            qs = qs.filter(category_id=cat)
        return qs

    @decorators.action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        orig = self.get_object()
        copy_title = f"{orig.title[:110]} (Copy)"
        copy_slug = f"{orig.slug[:40]}-copy-{orig.pk}"
        clone = Guide.objects.create(
            title=copy_title,
            slug=copy_slug,
            excerpt=orig.excerpt,
            body=orig.body,
            category=orig.category,
            cover_pattern=orig.cover_pattern,
            tags=orig.tags,
            status="draft",
            is_published=False,
            is_featured=False,
            reading_time=orig.reading_time,
            updated_by=request.user,
        )
        return response.Response(self.get_serializer(clone).data, status=status.HTTP_201_CREATED)


class AdminResourceViewSet(BaseAdminCRUDViewSet):
    queryset = Resource.objects.select_related("updated_by").all()
    serializer_class = AdminResourceSerializer
    search_fields = ("title", "description", "url")

    def get_queryset(self):
        qs = super().get_queryset()
        rtype = self.request.query_params.get("type", "").strip()
        lvl = self.request.query_params.get("level", "").strip()
        if rtype:
            qs = qs.filter(type=rtype)
        if lvl:
            qs = qs.filter(level=lvl)
        return qs

    @decorators.action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        orig = self.get_object()
        clone = Resource.objects.create(
            title=f"{orig.title[:90]} (Copy)",
            url=f"{orig.url.rstrip('/')}/copy-{orig.pk}",
            description=orig.description,
            type=orig.type,
            level=orig.level,
            is_featured=False,
            is_published=False,
            updated_by=request.user,
        )
        return response.Response(self.get_serializer(clone).data, status=status.HTTP_201_CREATED)


class AdminFAQViewSet(BaseAdminCRUDViewSet):
    queryset = FAQ.objects.select_related("updated_by").all()
    serializer_class = AdminFAQSerializer
    search_fields = ("question", "answer")

    def get_queryset(self):
        qs = super().get_queryset()
        grp = self.request.query_params.get("group", "").strip()
        if grp:
            qs = qs.filter(group=grp)
        return qs

    @decorators.action(detail=False, methods=["post"])
    def reorder(self, request):
        ordered_ids = request.data.get("ids", [])
        for idx, pk in enumerate(ordered_ids):
            FAQ.objects.filter(pk=pk).update(order=idx + 1, updated_by=request.user)
        _invalidate_public_caches()
        _log(request, "faq.reordered", "FAQ", "", f"Reordered {len(ordered_ids)} FAQs")
        return response.Response({"reordered": len(ordered_ids)})

    @decorators.action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        orig = self.get_object()
        clone = FAQ.objects.create(
            question=f"{orig.question[:190]} (Copy)",
            answer=orig.answer,
            group=orig.group,
            order=orig.order + 1,
            is_published=False,
            updated_by=request.user,
        )
        return response.Response(self.get_serializer(clone).data, status=status.HTTP_201_CREATED)


class AdminContentAnnouncementViewSet(BaseAdminCRUDViewSet):
    queryset = Announcement.objects.select_related("updated_by").all()
    serializer_class = AdminAnnouncementSerializer
    search_fields = ("title", "summary")
    publish_field = "is_active"

    def get_queryset(self):
        qs = super().get_queryset()
        tag = self.request.query_params.get("tag", "").strip()
        if tag:
            qs = qs.filter(tag=tag)
        return qs

    @decorators.action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        orig = self.get_object()
        clone = Announcement.objects.create(
            title=f"{orig.title[:90]} (Copy)",
            summary=orig.summary,
            tag=orig.tag,
            is_pinned=False,
            is_published=False,
            is_active=False,
            updated_by=request.user,
        )
        return response.Response(self.get_serializer(clone).data, status=status.HTTP_201_CREATED)


class AdminPagesSettingsView(views.APIView):
    """Schema-validated Site Settings editor for /web-admin/content/ Pages tab."""

    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        stored = {s.key: s for s in SiteSetting.objects.all()}
        items = []
        for key, default_val in DEFAULT_SITE_SETTINGS.items():
            val = default_val
            if key in stored:
                raw = stored[key].value
                val = raw["value"] if isinstance(raw, dict) and "value" in raw and len(raw) == 1 else raw
            items.append({"key": key, "value": val, "default": default_val})
        return response.Response({"results": items})

    def patch(self, request):
        updates = request.data.get("settings", request.data)
        errors = {}
        if "contact_email" in updates and "@" not in str(updates["contact_email"]):
            errors["contact_email"] = ["Enter a valid email address."]
        if "announcement_link" in updates:
            lnk = str(updates["announcement_link"]).strip()
            if lnk and not (lnk.startswith("/") or lnk.startswith("http://") or lnk.startswith("https://")):
                errors["announcement_link"] = ["Link must start with /, http://, or https://."]
        if errors:
            return response.Response(errors, status=status.HTTP_400_BAD_REQUEST)

        for key, val in updates.items():
            if key in DEFAULT_SITE_SETTINGS:
                SiteSetting.objects.update_or_create(key=key, defaults={"value": {"value": val}})
        _invalidate_public_caches()
        _log(request, "pages_settings.updated", "SiteSetting", "", "Updated pages site settings")
        return self.get(request)

    def post(self, request):
        # Reset keys to defaults
        keys = request.data.get("keys", list(DEFAULT_SITE_SETTINGS.keys()))
        SiteSetting.objects.filter(key__in=keys).delete()
        _invalidate_public_caches()
        return self.get(request)


class AdminCurriculumTrackViewSet(BaseAdminCRUDViewSet):
    queryset = Track.objects.prefetch_related("topics").select_related("updated_by").all()
    serializer_class = AdminTrackSerializer
    search_fields = ("title", "description", "slug")

    def destroy(self, request, *args, **kwargs):
        track = self.get_object()
        active_topics = track.topics.filter(is_deleted=False)
        if active_topics.exists():
            mode = request.query_params.get("mode", "")
            target_id = request.query_params.get("target_track")
            if mode == "delete_topics":
                active_topics.update(is_deleted=True, updated_by=request.user)
            elif mode == "move_topics" and target_id:
                target = Track.objects.filter(pk=target_id, is_deleted=False).exclude(pk=track.pk).first()
                if not target:
                    return response.Response({"detail": "Valid target track required."}, status=status.HTTP_400_BAD_REQUEST)
                active_topics.update(track=target, updated_by=request.user)
            else:
                return response.Response(
                    {"detail": "Track has topics. Specify mode=delete_topics or mode=move_topics&target_track=<id>."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return super().destroy(request, *args, **kwargs)

    @decorators.action(detail=False, methods=["post"])
    def reorder(self, request):
        ids = request.data.get("ids", [])
        for idx, pk in enumerate(ids):
            Track.objects.filter(pk=pk).update(order=idx + 1, updated_by=request.user)
        _invalidate_public_caches()
        _log(request, "track.reordered", "Track", "", f"Reordered {len(ids)} tracks")
        return response.Response({"reordered": len(ids)})


class AdminCurriculumTopicViewSet(BaseAdminCRUDViewSet):
    queryset = Topic.objects.select_related("track", "updated_by").prefetch_related("prerequisites", "resources").all()
    serializer_class = AdminTopicSerializer
    search_fields = ("title", "summary", "slug")

    def get_queryset(self):
        qs = super().get_queryset()
        track_id = self.request.query_params.get("track", "").strip()
        if track_id:
            qs = qs.filter(track_id=track_id)
        return qs

    @decorators.action(detail=False, methods=["post"])
    def reorder(self, request):
        ids = request.data.get("ids", [])
        for idx, pk in enumerate(ids):
            Topic.objects.filter(pk=pk).update(order=idx + 1, updated_by=request.user)
        _invalidate_public_caches()
        _log(request, "topic.reordered", "Topic", "", f"Reordered {len(ids)} topics")
        return response.Response({"reordered": len(ids)})

    @decorators.action(detail=False, methods=["post"])
    def bulk(self, request):
        if request.data.get("action") == "move":
            ids = request.data.get("ids", [])
            target_id = request.data.get("target_track")
            target = Track.objects.filter(pk=target_id, is_deleted=False).first()
            if not target:
                return response.Response({"detail": "Target track not found."}, status=status.HTTP_400_BAD_REQUEST)
            count = Topic.objects.filter(pk__in=ids).update(track=target, updated_by=request.user)
            _invalidate_public_caches()
            return response.Response({"moved": count})
        return super().bulk(request)

    @decorators.action(detail=False, methods=["get"])
    def export_csv(self, request):
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="curriculum_topics.csv"'
        writer = csv.writer(resp)
        writer.writerow(["track_slug", "title", "slug", "summary", "difficulty", "duration_minutes", "is_published"])
        for t in self.get_queryset():
            writer.writerow([t.track.slug, t.title, t.slug, t.summary, t.difficulty, t.duration_minutes, t.is_published])
        return resp

    @decorators.action(detail=False, methods=["post"])
    def import_csv(self, request):
        raw_csv = request.data.get("csv_text", "")
        commit = bool(request.data.get("commit", False))
        reader = csv.DictReader(io.StringIO(raw_csv))
        rows_out = []
        imported = 0

        for idx, row in enumerate(reader, start=1):
            track = Track.objects.filter(slug=(row.get("track_slug") or "").strip(), is_deleted=False).first()
            title = (row.get("title") or "").strip()
            summary = (row.get("summary") or "").strip()
            errs = []
            if not track:
                errs.append("Unknown track_slug")
            if len(title) < 3:
                errs.append("Title min 3 chars")
            if len(summary) < 10:
                errs.append("Summary min 10 chars")

            valid = len(errs) == 0
            if valid and commit:
                slug = (row.get("slug") or slugify(title)).strip().lower()
                if not Topic.objects.filter(track=track, slug=slug).exists():
                    Topic.objects.create(
                        track=track,
                        title=title,
                        slug=slug,
                        summary=summary,
                        difficulty=int(row.get("difficulty") or 2),
                        duration_minutes=int(row.get("duration_minutes") or 20),
                        is_published=str(row.get("is_published", "true")).lower() in ("true", "1", "yes"),
                        updated_by=request.user,
                    )
                    imported += 1

            rows_out.append({"row": idx, "title": title, "valid": valid, "errors": errs})

        if imported:
            _invalidate_public_caches()
        return response.Response({"rows": rows_out, "imported": imported})

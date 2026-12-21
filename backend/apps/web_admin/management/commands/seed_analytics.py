import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.web_admin.models import ActivityLog, Event, Notification, PageView


class Command(BaseCommand):
    help = "Seed realistic PageViews, Events, ActivityLogs, and Notifications for analytics."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=90, help="Number of past days to seed")

    def handle(self, *args, **options):
        days = max(1, options["days"])
        now = timezone.now()
        paths = ["/", "/curriculum/", "/guides/", "/resources/", "/roadmap/", "/faq/", "/about/", "/contact/"]
        devices = ["desktop", "desktop", "desktop", "mobile", "mobile", "tablet"]
        browsers = ["Chrome", "Chrome", "Safari", "Firefox", "Edge"]
        referrers = ["", "", "https://github.com/", "https://google.com/", "https://duckduckgo.com/"]

        views_to_create = []
        for day_offset in range(days):
            day_base = now - timedelta(days=day_offset)
            daily_count = random.randint(8, 22)
            for _ in range(daily_count):
                ts = day_base.replace(
                    hour=random.randint(0, 23),
                    minute=random.randint(0, 59),
                    second=random.randint(0, 59),
                )
                pv = PageView(
                    path=random.choice(paths),
                    session_key=f"seed-{day_offset}-{random.randint(1, 10)}",
                    referrer=random.choice(referrers),
                    device_type=random.choice(devices),
                    browser=random.choice(browsers),
                    duration_ms=random.randint(4000, 95000),
                )
                pv.created_at = ts
                views_to_create.append(pv)

        created = PageView.objects.bulk_create(views_to_create)
        # Update created_at timestamps since auto_now_add overrides on bulk_create
        for pv, orig in zip(created, views_to_create):
            if orig.created_at != pv.created_at:
                PageView.objects.filter(pk=pv.pk).update(created_at=orig.created_at)

        for term in ("python", "algorithms", "sql", "binary search", "big-o"):
            Event.objects.create(name="search", path="/search/", meta={"query": term})

        ActivityLog.objects.get_or_create(
            action="system.seeded",
            defaults={"summary": f"Seeded {len(created)} analytics page views ({days} days)"},
        )
        Notification.objects.get_or_create(
            title="Analytics seeded",
            defaults={"kind": "system", "body": f"Loaded {days} days of sample traffic."},
        )

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(created)} PageViews across {days} days."))

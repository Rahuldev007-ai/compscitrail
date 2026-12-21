from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.curriculum.models import Topic, Track
from apps.pages.models import FAQ, Guide, GuideCategory, Resource
from apps.public_site.models import Announcement


class Command(BaseCommand):
    help = "Seed CompSciTrail pages with guides, resources, FAQs, announcements, and sample tracks."

    def handle(self, *args, **options):
        cat_alg, _ = GuideCategory.objects.get_or_create(slug="algorithms", defaults={"name": "Algorithms"})
        cat_sys, _ = GuideCategory.objects.get_or_create(slug="systems", defaults={"name": "Systems"})
        cat_craft, _ = GuideCategory.objects.get_or_create(slug="engineering", defaults={"name": "Engineering"})

        guides_data = [
            {
                "slug": "thinking-in-big-o",
                "title": "Thinking in Big-O Without Memorizing Formulas",
                "excerpt": "How to reason about time and space growth by counting work per input element.",
                "category": cat_alg,
                "cover_pattern": "grid",
                "reading_time": 6,
                "is_featured": True,
                "body": (
                    "<h2>Why growth rate matters</h2>"
                    "<p>As inputs scale, constant factors fade behind the shape of the loop structure.</p>"
                    "<h2>Counting operations</h2>"
                    "<pre><code>def has_duplicate(items):\n    seen = set()\n    for item in items:\n        if item in seen:\n            return True\n        seen.add(item)\n    return False</code></pre>"
                    "<h2>Comparing trade-offs</h2>"
                    "<p>Trading O(n) extra memory for O(n) time often turns quadratic bottlenecks into linear passes.</p>"
                ),
            },
            {
                "slug": "binary-search-invariants",
                "title": "Writing Bug-Free Binary Search With Loop Invariants",
                "excerpt": "Eliminate off-by-one errors by keeping your search interval explicit.",
                "category": cat_alg,
                "cover_pattern": "lines",
                "reading_time": 5,
                "is_featured": False,
                "body": (
                    "<h2>Define the interval</h2>"
                    "<p>Choose closed [low, high] bounds and preserve the invariant on every iteration.</p>"
                    "<h2>Reference implementation</h2>"
                    "<pre><code>def search(nums, target):\n    lo, hi = 0, len(nums) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if nums[mid] == target:\n            return mid\n        if nums[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1</code></pre>"
                ),
            },
            {
                "slug": "relational-indexes-explained",
                "title": "How B-Tree Indexes Speed Up PostgreSQL Queries",
                "excerpt": "Understand index selectivity, composite keys, and when sequential scans win.",
                "category": cat_sys,
                "cover_pattern": "dots",
                "reading_time": 7,
                "is_featured": False,
                "body": (
                    "<h2>Balanced trees on disk</h2>"
                    "<p>B-Tree nodes align with database pages so lookups finish in a handful of hops.</p>"
                    "<h2>Inspecting query plans</h2>"
                    "<pre><code>EXPLAIN ANALYZE\nSELECT id, title FROM curriculum_track WHERE slug = 'python-core';</code></pre>"
                ),
            },
            {
                "slug": "http-request-lifecycle",
                "title": "Inside a Single HTTP Request and Response",
                "excerpt": "Trace DNS resolution, TLS handshakes, headers, and Django middleware.",
                "category": cat_sys,
                "cover_pattern": "grid",
                "reading_time": 6,
                "is_featured": False,
                "body": (
                    "<h2>From URL to socket</h2>"
                    "<p>Before Django sees a request, DNS and TLS establish a trusted transport channel.</p>"
                    "<h2>Middleware layers</h2>"
                    "<p>Security, session, and authentication middleware wrap every view cleanly.</p>"
                ),
            },
            {
                "slug": "clean-rest-contracts",
                "title": "Designing Calm, Predictable REST API Contracts",
                "excerpt": "Consistent status codes, pagination envelopes, and explicit permissions.",
                "category": cat_craft,
                "cover_pattern": "lines",
                "reading_time": 5,
                "is_featured": False,
                "body": (
                    "<h2>Resource naming</h2>"
                    "<p>Use plural nouns and standard HTTP verbs instead of action-heavy endpoints.</p>"
                    "<h2>Pagination by default</h2>"
                    "<p>Bound every list response so clients remain fast as datasets grow.</p>"
                ),
            },
            {
                "slug": "testing-django-apis",
                "title": "Practical Testing Patterns for Django REST Framework",
                "excerpt": "Verify permissions, error payloads, and edge cases with APIClient.",
                "category": cat_craft,
                "cover_pattern": "dots",
                "reading_time": 5,
                "is_featured": False,
                "body": (
                    "<h2>Test the contract</h2>"
                    "<p>Assert anonymous, authenticated, and staff outcomes on every protected route.</p>"
                    "<pre><code>self.client.force_authenticate(user=self.staff)\nres = self.client.get('/api/web-admin/overview/')\nself.assertEqual(res.status_code, 200)</code></pre>"
                ),
            },
        ]

        for idx, g in enumerate(guides_data):
            Guide.objects.update_or_create(
                slug=g["slug"],
                defaults={
                    **g,
                    "is_published": True,
                    "published_at": timezone.now() - timezone.timedelta(days=idx * 4),
                },
            )

        resources_data = [
            ("Python Standard Library Reference", "https://docs.python.org/3/library/", "Official documentation for built-in modules and data types.", "cheat_sheet", "beginner", True),
            ("Big-O Complexity Cheat Sheet", "https://www.bigocheatsheet.com/", "Quick reference for sorting and data structure complexities.", "cheat_sheet", "beginner", True),
            ("SQL Joins Visual Guide", "https://www.postgresql.org/docs/current/queries-table-expressions.html", "PostgreSQL guide to inner, outer, and cross joins.", "cheat_sheet", "intermediate", False),
            ("HTTP Status Codes Reference", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Status", "MDN catalog of 2xx, 3xx, 4xx, and 5xx semantics.", "cheat_sheet", "beginner", False),
            ("Git Command Quick Reference", "https://git-scm.com/docs", "Essential branching, rebasing, and inspection commands.", "cheat_sheet", "beginner", False),
            ("Django REST Framework Docs", "https://www.django-rest-framework.org/", "Serializers, viewsets, permissions, and pagination reference.", "tool", "intermediate", True),
            ("PostgreSQL EXPLAIN Visualizer", "https://explain.dalibo.com/", "Inspect query execution plans and index usage.", "tool", "advanced", False),
            ("Python Tutor Visualizer", "https://pythontutor.com/", "Step-by-step memory and call-stack visualization.", "tool", "beginner", False),
            ("Designing Data-Intensive Applications", "https://dataintensive.net/", "Foundational text on storage, replication, and distributed systems.", "book", "advanced", True),
            ("Think Python (3rd Edition)", "https://allendowney.github.io/ThinkPython/", "Clear introduction to programming and problem solving.", "book", "beginner", False),
            ("Operating Systems: Three Easy Pieces", "https://pages.cs.wisc.edu/~remzi/OSTEP/", "Free textbook on virtualization, concurrency, and persistence.", "book", "intermediate", False),
            ("Exercism Python Track", "https://exercism.org/tracks/python", "Mentored coding exercises focused on clean idiomatic solutions.", "practice", "beginner", True),
            ("Advent of Code Archive", "https://adventofcode.com/", "Algorithmic puzzles ideal for practicing parsing and graphs.", "practice", "intermediate", False),
            ("MIT 6.006 Introduction to Algorithms", "https://ocw.mit.edu/", "University lectures covering trees, hashing, and dynamic programming.", "video", "intermediate", True),
            ("CS50 Computer Science Lectures", "https://cs50.harvard.edu/", "Foundational lectures from C and memory to web engineering.", "video", "beginner", False),
        ]

        for title, url, desc, rtype, level, featured in resources_data:
            Resource.objects.update_or_create(
                title=title,
                defaults={
                    "url": url,
                    "description": desc,
                    "type": rtype,
                    "level": level,
                    "is_featured": featured,
                },
            )

        faqs_data = [
            ("account", 1, "How do I sign in to CompSciTrail?", "Use the Login page with your username and password. Your session uses JWT tokens stored securely in your browser."),
            ("account", 2, "Can I change my display name and bio?", "Yes. Open Learning Panel -> Edit Profile to update your display name and bio at any time."),
            ("account", 3, "Why is my role field marked Read only?", "Account roles (such as student or staff) are managed by administrators for security."),
            ("learning", 1, "What order should I follow in the curriculum?", "Start with the Learning Roadmap to see the recommended progression from Basics through Projects."),
            ("learning", 2, "Are the guides and resources free?", "Yes. All public guides, curriculum tracks, and curated toolkit resources are free to browse."),
            ("learning", 3, "How often are new topics added?", "New guides and curriculum topics are published weekly."),
            ("technical", 1, "What stack powers CompSciTrail?", "The platform runs on Django, Django REST Framework, SimpleJWT, and PostgreSQL."),
            ("technical", 2, "Does the API require authentication for reading tracks?", "Public announcements, curriculum tracks, guides, and resources are readable without signing in."),
            ("technical", 3, "How are JWT tokens refreshed?", "The built-in API helper automatically refreshes expired access tokens using your refresh token."),
            ("privacy", 1, "What data is stored when I submit the contact form?", "Only your name, email, subject, and message are saved so staff can respond."),
            ("privacy", 2, "Can I request removal of my profile data?", "Yes. Reach out via the Contact page with your username and we will process your request."),
            ("privacy", 3, "Do you use third-party ad trackers?", "No. CompSciTrail does not embed third-party advertising trackers."),
        ]

        for group, order, question, answer in faqs_data:
            FAQ.objects.update_or_create(
                question=question,
                defaults={"group": group, "order": order, "answer": answer},
            )

        announcements_data = [
            ("New: Learning Roadmap & Editorial Guides", "Explore the interactive 8-step Computing Science roadmap and six new in-depth guides."),
            ("Improved: User Panel & Profile Settings", "Manage your display name and bio with instant toast feedback and responsive tables."),
            ("New: Staff Web Admin Directory", "Staff can now search users, inspect roles, and manage platform content in one place."),
            ("Fix: Mobile Navigation & Accessibility", "Added skip-to-content links, keyboard focus rings, and a full-screen mobile drawer."),
        ]

        for title, summary in announcements_data:
            Announcement.objects.get_or_create(
                title=title, defaults={"summary": summary, "is_published": True}
            )

        if not Track.objects.exists():
            t1 = Track.objects.create(slug="python-foundations", title="Python Foundations", description="Core syntax, functions, and clean problem solving.", order=1)
            Topic.objects.create(track=t1, slug="variables-types", title="Variables & Types", order=1)
            Topic.objects.create(track=t1, slug="control-flow", title="Control Flow & Loops", order=2)

            t2 = Track.objects.create(slug="data-structures", title="Data Structures", description="Arrays, hash maps, stacks, queues, and trees.", order=2)
            Topic.objects.create(track=t2, slug="arrays-hashing", title="Arrays & Hash Maps", order=1)
            Topic.objects.create(track=t2, slug="trees-graphs", title="Trees & Graphs", order=2)

            t3 = Track.objects.create(slug="databases-sql", title="Databases & SQL", description="Relational schemas, queries, and PostgreSQL indexing.", order=3)
            Topic.objects.create(track=t3, slug="relational-modeling", title="Relational Modeling", order=1)

        self.stdout.write(self.style.SUCCESS("Seeded CompSciTrail pages, announcements, and starter tracks."))

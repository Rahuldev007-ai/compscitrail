from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Seed CompSciTrail content (guides, resources, FAQs, announcements, tracks, topics)."

    def handle(self, *args, **options):
        call_command("seed_pages")
        self.stdout.write(self.style.SUCCESS("seed_content completed."))

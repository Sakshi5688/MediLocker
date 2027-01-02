import base64
import secrets

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Add a record encryption key to .env, only if there is none."

    def handle(self, *args, **options):
        if settings.RECORD_KEY:
            self.stdout.write("RECORD_KEY already exists. Left unchanged.")
            return
        key = base64.b64encode(secrets.token_bytes(32)).decode()
        with open(settings.BASE_DIR / ".env", "a", encoding="utf-8") as env:
            env.write(f"\nRECORD_KEY={key}\n")
        self.stdout.write("RECORD_KEY added to .env. Keep a private copy: without it, records are lost.")

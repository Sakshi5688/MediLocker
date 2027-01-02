from django.core.management.base import BaseCommand

from records.models import MedicalRecord


class Command(BaseCommand):
    help = "Show what is really stored for the newest records."

    def handle(self, *args, **options):
        for record in MedicalRecord.objects.all()[:3]:
            stored = bytes(record.content)
            self.stdout.write(f"Record {record.pk}: {stored[:48].hex()}... ({len(stored)} bytes)")

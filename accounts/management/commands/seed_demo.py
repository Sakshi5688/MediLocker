from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.models import PatientProfile, Role, User

DEMO_PASSWORD = "Demo@Medi2026"


class Command(BaseCommand):
    help = "Create one made-up demo user for each role (development only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo only runs when DEBUG=True.")
        for role in Role:
            user, created = User.objects.get_or_create(
                username=f"demo_{role.value}",
                defaults={"role": role.value, "first_name": "Demo", "last_name": role.label},
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
            if role == Role.ADMIN:
                # Lets the demo admin open Django's /admin pages.
                user.is_staff = user.is_superuser = True
                user.save(update_fields=["is_staff", "is_superuser"])
            if role == Role.PATIENT:
                PatientProfile.objects.get_or_create(user=user)
        self.stdout.write(f"Demo users are ready. Password for all: {DEMO_PASSWORD}")

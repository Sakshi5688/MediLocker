"""A scan opens a short "visit": the only way a doctor reaches a patient's records."""

import time

from .models import SmartCard

VISIT_SECONDS = 15 * 60
KEY = "visit"


def start_visit(request, card):
    request.session[KEY] = {"card": card.pk, "until": time.time() + VISIT_SECONDS}


def end_visit(request):
    request.session.pop(KEY, None)


def visit_patient(request):
    """The patient of the current visit, or None if it expired or the card was blocked."""
    visit = request.session.get(KEY)
    if not visit or visit["until"] < time.time():
        return None
    card = (
        SmartCard.objects.select_related("patient__user")
        .filter(pk=visit["card"], status=SmartCard.Status.ACTIVE)
        .first()
    )
    return card.patient if card else None

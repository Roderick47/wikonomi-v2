from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from core.models import Business, Notification, PriceReport
from .models import Stewardship, Review

OPEN = ("reserved", "review", "active")
LIMIT = 5


def evidence(user_id, store_id, market, start, due):
    return PriceReport.objects.filter(
        user_id=user_id, business_id=store_id, country_code=market,
        observed_at__gte=start, observed_at__lt=due, marked_for_deletion=False,
    ).filter(Q(photos__isnull=False) | (Q(image__isnull=False) & ~Q(image="")))


def progress(slot):
    start = slot.reviewed_at or slot.started
    reports = evidence(slot.member.user_id, slot.store_id, slot.store.country_code, start, slot.due)
    return reports.values("product_id").distinct().count()


def target(slot):
    return 5 if slot.reviewed_at else 20


@transaction.atomic
def reserve(member, store_id, market):
    get_user_model().objects.select_for_update().get(pk=member.user_id)
    store = Business.objects.select_for_update().get(pk=store_id, country_code=market)
    now = timezone.now()
    Stewardship.objects.filter(store=store, state__in=OPEN, due__lte=now).update(state="expired")
    if Stewardship.objects.filter(store=store, state__in=OPEN).exists():
        raise ValueError("This store already has a reservation or steward. You can still promote it.")
    if Stewardship.objects.filter(member=member, store=store, due__gt=now-timedelta(days=1)).exists():
        raise ValueError("Please wait until a day after the previous term ends before reserving again.")
    current = Stewardship.objects.filter(member=member, state__in=("reserved", "review"), reviewed_at__isnull=True, due__gt=now)
    if current.count() >= LIMIT:
        raise ValueError("You already have five pending reservations.")
    slot = Stewardship.objects.create(member=member, store=store, started=now, due=now+timedelta(days=14))
    Notification.objects.create(user_id=member.user_id, business=store, target_url="/v3/#/earn",
                                message=f"{store.name[:160]} reserved. Complete your missions in 14 days.")
    return slot


@transaction.atomic
def review(pk, staff, approve):
    slot = Stewardship.objects.select_for_update().get(pk=pk)
    now = timezone.now()
    if not staff.is_staff or not staff.has_perm("earn.change_stewardship") or staff.pk == slot.member.user_id:
        return False
    if slot.state not in OPEN or slot.due <= now:
        return False
    evidence = slot.evidence
    if approve:
        if slot.state != "review" or progress(slot) < target(slot) or not slot.evidence:
            return False
        slot.state = "active"
        slot.reviewed_at = now
        slot.due = now + timedelta(days=30)
        slot.evidence = ""
    else:
        slot.state = "released"
    slot.reviewer = staff
    slot.save()
    Review.objects.create(slot=slot, staff=staff, approved=approve, evidence=evidence, at=now)
    status = "approved for 30 days" if approve else "released"
    Notification.objects.create(user_id=slot.member.user_id, business=slot.store, target_url="/v3/#/earn",
                                message=f"{slot.store.name[:160]} stewardship {status}.")
    return True

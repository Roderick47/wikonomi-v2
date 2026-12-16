"""Internal pilot only. Callers must independently verify the transaction.
No HTTP endpoints, payment integration, balance or payout actions.
"""
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone

from .models import Commission, Stewardship, SubscriptionAttribution


def record(source, amount, currency, **owner):
    amount = Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if not source or amount <= 0 or len(currency) != 3 or not currency.isalpha():
        raise ValueError("Invalid pilot entry")
    values = dict(amount=amount, currency=currency.upper(), **owner)
    row, created = Commission.objects.get_or_create(source=source, defaults=values)
    if not created and any(getattr(row, k) != v for k, v in values.items()):
        raise ValueError("Conflicting transaction")
    return row


@transaction.atomic
def subscription(slot_id, invoice, net, currency):
    slot = Stewardship.objects.select_for_update().get(pk=slot_id)
    now = timezone.now()
    if not invoice or slot.state != "active" or not slot.reviewed_at or slot.due <= now:
        raise ValueError("An active, reviewed stewardship is required")
    window, _ = SubscriptionAttribution.objects.get_or_create(
        store=slot.store, defaults={"slot": slot, "first_paid": now})
    start = window.first_paid
    try:
        end = start.replace(year=start.year + 1)
    except ValueError:  # Leap day
        end = start.replace(year=start.year + 1, day=28)
    if window.slot_id != slot.pk or not start <= now < end:
        raise ValueError("Outside the original attribution window")
    return record("invoice:" + invoice, Decimal(net) / 2, currency, stewardship=slot)


def sale(campaign, order, product_id, buyer_id, agreed_amount, currency):
    if not order or not buyer_id or buyer_id == campaign.member.user_id or not product_id or campaign.product_id != product_id:
        raise ValueError("No qualifying product referral")
    return record("sale:" + order, agreed_amount, currency, campaign=campaign)

import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


class Contributor(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    def __str__(self):
        return f"WK-{self.code.hex.upper()}"


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def register(sender, instance, created, raw, using, **kwargs):
    if created and not raw:
        Contributor.objects.using(using).get_or_create(user=instance)


class Completion(models.Model):
    member = models.ForeignKey(Contributor, on_delete=models.CASCADE)
    lesson = models.CharField(max_length=40)
    completed = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("member", "lesson")


class Campaign(models.Model):
    member = models.ForeignKey(Contributor, on_delete=models.CASCADE)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    market = models.CharField(max_length=2)
    product = models.ForeignKey("core.Product", null=True, on_delete=models.CASCADE)
    store = models.ForeignKey("core.Business", null=True, on_delete=models.CASCADE)
    visits = models.PositiveBigIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(product=None) ^ Q(store=None), name="earn_one_target"),
            models.UniqueConstraint(fields=["member", "market", "product"], name="earn_product_link"),
            models.UniqueConstraint(fields=["member", "market", "store"], name="earn_store_link"),
        ]


class Stewardship(models.Model):
    member = models.ForeignKey(Contributor, on_delete=models.CASCADE)
    store = models.ForeignKey("core.Business", on_delete=models.CASCADE)
    started = models.DateTimeField(default=timezone.now)
    due = models.DateTimeField()
    state = models.CharField(max_length=12, default="reserved", choices=[
        (x, x.title()) for x in ("reserved", "review", "active", "expired", "released")])
    evidence = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True)
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["store"],
            condition=Q(state__in=["reserved", "review", "active"]), name="earn_one_steward")]


class Commission(models.Model):
    """Internal, non-payable attribution record. No external payout credentials."""
    source = models.CharField(max_length=160, unique=True)
    campaign = models.ForeignKey(Campaign, null=True, on_delete=models.PROTECT)
    stewardship = models.ForeignKey(Stewardship, null=True, on_delete=models.PROTECT)
    currency = models.CharField(max_length=3)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    recorded = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(campaign=None) ^ Q(stewardship=None), name="earn_one_source"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="earn_positive_amount"),
        ]


class Review(models.Model):
    slot = models.ForeignKey(Stewardship, on_delete=models.CASCADE)
    staff = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    at = models.DateTimeField(default=timezone.now)
    evidence = models.TextField()
    approved = models.BooleanField()


class SubscriptionAttribution(models.Model):
    # One window per business, including cancellations and re-subscriptions.
    store = models.OneToOneField("core.Business", on_delete=models.PROTECT)
    slot = models.OneToOneField(Stewardship, on_delete=models.PROTECT)
    first_paid = models.DateTimeField()


class PushDevice(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    endpoint = models.URLField(max_length=2048, unique=True)
    last_sent = models.DateTimeField(default=timezone.now)


class DraftReceipt(models.Model):
    token = models.UUIDField(primary_key=True)
    report = models.OneToOneField("core.PriceReport", null=True, on_delete=models.SET_NULL)

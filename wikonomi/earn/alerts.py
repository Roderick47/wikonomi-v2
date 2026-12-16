import os
from datetime import timedelta
from urllib.parse import urlsplit

from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from core.models import Notification
from .models import PushDevice, Stewardship
from .services import OPEN


def push_key():
    if os.environ.get("VAPID_PRIVATE_KEY") and os.environ.get("VAPID_SUBJECT"):
        return os.environ.get("VAPID_PUBLIC_KEY", "")
    return ""


def valid_endpoint(endpoint):
    if len(endpoint) > 2048 or not endpoint.isascii():
        return False
    try:
        parts = urlsplit(endpoint)
    except ValueError:
        return False
    hosts = {"fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com"}
    return (parts.scheme == "https" and parts.netloc in hosts and len(parts.path) > 1
            and not parts.fragment and not any(c.isspace() for c in endpoint))


def reminders(user=None):
    now = timezone.now()
    slots = Stewardship.objects.filter(state__in=OPEN, due__gt=now,
                                      due__lte=now+timedelta(days=3)).select_related("member", "store")
    if user:
        slots = slots.filter(member__user=user)
    for slot in slots:
        with transaction.atomic():
            locked = Stewardship.objects.select_for_update().filter(pk=slot.pk, due=slot.due, state__in=OPEN).first()
            if locked:
                message = f"{slot.store.name[:140]} · Stewardship deadline {timezone.localtime(slot.due):%d %b %Y %H:%M %Z}. Check Earn."
                Notification.objects.get_or_create(user_id=slot.member.user_id, business_id=slot.store_id,
                                                   message=message, target_url="/v3/#/earn")


@never_cache
@require_http_methods(["GET", "POST"])
def alerts(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Sign in to see notifications."}, status=403)
    rows = Notification.objects.filter(user=request.user, muted=False)
    if request.method == "GET" and request.GET.get("summary") == "1":
        return JsonResponse({"unread": rows.filter(is_read=False).count()})
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "refresh":
            reminders(request.user)
        elif action == "read":
            key = request.POST.get("id", "")
            if not key.isascii() or not key.isdigit() or len(key) > 18:
                return JsonResponse({"error": "Invalid notification."}, status=400)
            rows.filter(pk=int(key)).update(is_read=True)
        elif action in {"subscribe", "unsubscribe"}:
            endpoint = request.POST.get("endpoint", "")
            if not valid_endpoint(endpoint):
                return JsonResponse({"error": "Push provider not supported."}, status=400)
            if action == "unsubscribe":
                PushDevice.objects.filter(user=request.user, endpoint=endpoint).delete()
            elif push_key():
                device, created = PushDevice.objects.get_or_create(endpoint=endpoint, defaults={"user": request.user})
                if not created and device.user_id != request.user.pk:
                    return JsonResponse({"error": "Disable push for the original account first."}, status=409)
            else:
                return JsonResponse({"error": "Push is not configured."}, status=503)
        else:
            return JsonResponse({"error": "Unknown action."}, status=400)
    return JsonResponse({
        "unread": rows.filter(is_read=False).count(), "key": push_key(),
        "items": [{"id": n.pk, "message": n.message, "read": n.is_read, "date": n.created_at.isoformat(),
                   "earn": n.target_url == "/v3/#/earn"} for n in rows.order_by("is_read", "-created_at", "-pk")[:30]],
    })

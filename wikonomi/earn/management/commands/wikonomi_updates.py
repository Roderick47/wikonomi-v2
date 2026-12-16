"""Schedule periodically to send generic, opt-in reminders while the app is closed."""
import os

import requests
from django.core.management.base import BaseCommand
from django.utils import timezone
from pywebpush import WebPushException, webpush

from core.models import Notification
from earn.alerts import push_key, reminders, valid_endpoint
from earn.models import PushDevice


class NoRedirectSession(requests.Session):
    def request(self, method, url, **kwargs):
        kwargs["allow_redirects"] = False
        return super().request(method, url, **kwargs)


class Command(BaseCommand):
    help = "Create deadline reminders and notify opted-in devices of new unread activity."

    def handle(self, **options):
        if os.environ.get("WIKONOMI_V3") != "1":
            return
        reminders()
        if not push_key():
            return
        with NoRedirectSession() as session:
            for device in PushDevice.objects.filter(user__is_active=True).iterator():
                now = timezone.now()
                if not valid_endpoint(device.endpoint) or not Notification.objects.filter(
                        user_id=device.user_id, is_read=False, muted=False, created_at__gt=device.last_sent,
                        created_at__lte=now).exists():
                    continue
                try:
                    webpush(subscription_info={"endpoint": device.endpoint}, data=None,
                            vapid_private_key=os.environ["VAPID_PRIVATE_KEY"],
                            vapid_claims={"sub": os.environ["VAPID_SUBJECT"]},
                            timeout=6, ttl=3600, requests_session=session)
                except WebPushException as exc:
                    if getattr(exc.response, "status_code", None) in (404, 410):
                        device.delete()
                    else:
                        self.stderr.write(f"Push failed for device {device.pk}")
                except requests.RequestException:
                    self.stderr.write(f"Delivery unavailable for device {device.pk}")
                else:
                    PushDevice.objects.filter(pk=device.pk).update(last_sent=now)

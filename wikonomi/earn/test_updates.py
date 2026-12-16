import json
import os
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth.models import AnonymousUser, User
from django.core.management import call_command
from django.test import RequestFactory, TestCase
from django.utils import timezone

from core.models import Business, Notification, PriceReport, Product
from core.pwa import icon, manifest
from core.storefront import SubmitPrice
from .alerts import alerts, reminders, valid_endpoint
from .models import DraftReceipt, PushDevice, Stewardship
from .services import reserve


class UpdateTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user("pilot-one")
        self.other = User.objects.create_user("pilot-two")
        self.store = Business.objects.create(name="Market A", slug="market-a")

    def inbox(self, user, **post):
        request = self.factory.post("/", post) if post else self.factory.get("/")
        request.user = user
        return alerts(request)

    def test_private_inbox(self):
        own = Notification.objects.create(user=self.user, message="Your price")
        Notification.objects.create(user=self.user, message="Muted", muted=True)
        other = Notification.objects.create(user=self.other, message="Private")
        self.assertEqual(self.inbox(AnonymousUser()).status_code, 403)
        response = self.inbox(self.user, action="read", id=other.pk)
        self.assertIn("no-store", response["Cache-Control"])
        body = json.loads(response.content)
        self.assertEqual(body["unread"], 1)
        self.assertEqual([n["message"] for n in body["items"]], ["Your price"])
        other.refresh_from_db()
        self.assertFalse(other.is_read)
        self.assertEqual(json.loads(self.inbox(self.user, action="read", id=own.pk).content)["unread"], 0)

    def test_reminders(self):
        slot = reserve(self.user.contributor, self.store.pk, "PG")
        reminders()
        self.assertEqual(Notification.objects.filter(user=self.user).count(), 1)
        Stewardship.objects.filter(pk=slot.pk).update(due=timezone.now()+timedelta(days=1))
        reminders()
        reminders()
        self.assertEqual(Notification.objects.filter(user=self.user).count(), 2)

    def test_draft_retry(self):
        Product.objects.create(name="Brown rice", slug="brown-rice")
        token = str(uuid4())
        for amount, expected in [("0", 400), ("6.50", 201), ("6.50", 409)]:
            request = self.factory.post("/", dict(product_name="Brown rice", business_name="Market A",
                                                  currency="PGK", price=amount, latitude="-9.46",
                                                  longitude="147.17", draft_token=token))
            request.user = self.user
            request.market_currency = "PGK"
            request.market_country_code = "PG"
            self.assertEqual(SubmitPrice.as_view()(request).status_code, expected)
        self.assertEqual(PriceReport.objects.count(), 1)
        self.assertEqual(DraftReceipt.objects.get().report, PriceReport.objects.get())

    def test_manifest(self):
        request = self.factory.get("/")
        self.assertEqual(json.loads(manifest(request).content)["scope"], "/v3/")
        for size in (180, 192, 512):
            self.assertEqual(int.from_bytes(icon(request, size).content[16:20], "big"), size)

    @patch.dict(os.environ, WIKONOMI_V3="1", VAPID_PRIVATE_KEY="test", VAPID_PUBLIC_KEY="test", VAPID_SUBJECT="test")
    @patch("earn.management.commands.wikonomi_updates.webpush")
    def test_opt_in_and_dedup(self, send):
        self.assertFalse(valid_endpoint("https://example.org/note"))
        endpoint = "https://fcm.googleapis.com/fcm/send/test"
        self.assertEqual(self.inbox(self.user, action="subscribe", endpoint=endpoint).status_code, 200)
        self.assertEqual(self.inbox(self.other, action="subscribe", endpoint=endpoint).status_code, 409)
        Notification.objects.create(user=self.user, message="private text")
        call_command("wikonomi_updates")
        call_command("wikonomi_updates")
        send.assert_called_once()
        self.assertIsNone(send.call_args.kwargs["data"])
        self.inbox(self.user, action="unsubscribe", endpoint=endpoint)
        self.assertFalse(PushDevice.objects.exists())

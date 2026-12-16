import json
from datetime import timedelta

from django.contrib.auth.models import AnonymousUser, User
from django.test import RequestFactory, TestCase, override_settings
from django.urls import path
from django.utils import timezone

from core.models import Product, Business, PriceReport
from .models import Campaign, Commission, Contributor, Stewardship
from .services import progress, reserve, review
from .views import earn, follow

urlpatterns = [
    path("r/<uuid:token>/", follow, name="earn_link"),
    path("store/<int:pk>/", earn, name="business_detail"),
    path("product/<int:pk>/", earn, name="product_detail"),
]


@override_settings(ROOT_URLCONF=__name__)
class EarnTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("alice")
        self.b = User.objects.create_user("bob")
        self.shop = Business.objects.create(name="Shop", slug="shop")
        self.factory = RequestFactory()

    def request(self, user, **post):
        r = self.factory.post("/", post) if post else self.factory.get("/")
        r.user = user
        r.market_country_code = "PG"
        return earn(r)

    def test_ids_and_academy(self):
        self.assertNotEqual(self.a.contributor.code, self.b.contributor.code)
        self.assertEqual(Contributor.objects.filter(user=self.a).count(), 1)
        for user in [AnonymousUser(), self.a]:
            self.assertEqual(len(json.loads(self.request(user).content)["lessons"]), 10)
            for choice, status in [(0, 400), (1, 200), (1, 200)]:
                response = self.request(user, action="lesson", key="research", choice=choice)
                self.assertEqual(response.status_code, status)
        self.assertEqual(json.loads(self.request(self.a).content)["xp"], 50)
        self.assertEqual(json.loads(self.request(self.b).content)["xp"], 0)

    def test_open_promotion(self):
        reserve(self.a.contributor, self.shop.pk, "PG")
        for _ in range(2):
            self.assertEqual(self.request(self.b, action="link", kind="store", id=self.shop.pk).status_code, 200)
        campaign = Campaign.objects.get()
        self.assertEqual(campaign.member, self.b.contributor)
        r = self.factory.get("/")
        r.session = {}
        r.user = self.b
        follow(r, campaign.token)
        self.assertFalse(r.session)
        r.user = AnonymousUser()
        for _ in range(2):
            self.assertEqual(follow(r, campaign.token).url, f"/store/{self.shop.pk}/")
        campaign.refresh_from_db()
        self.assertEqual(campaign.visits, 1)
        self.assertFalse(Commission.objects.exists())

    def test_market_and_guest(self):
        self.assertEqual(self.request(AnonymousUser(), action="reserve", id=self.shop.pk).status_code, 403)
        au = Business.objects.create(name="Other", slug="other", country_code="AU")
        self.assertEqual(self.request(self.a, action="reserve", id=au.pk).status_code, 404)
        self.assertEqual(self.request(self.b, action="link", id=au.pk, kind="store").status_code, 400)

    def test_limits_and_expiry(self):
        slot = reserve(self.a.contributor, self.shop.pk, "PG")
        with self.assertRaises(ValueError):
            reserve(self.b.contributor, self.shop.pk, "PG")
        self.assertEqual(self.request(self.b, action="release", id=slot.pk).status_code, 404)
        for i in range(5):
            shop = Business.objects.create(name=str(i), slug=str(i))
            self.assertEqual(self.request(self.a, action="reserve", id=shop.pk).status_code, 200 if i < 4 else 400)
        slot.due = timezone.now() - timedelta(days=1)
        slot.save()
        reserve(self.b.contributor, self.shop.pk, "PG")
        slot.refresh_from_db()
        self.assertEqual(slot.state, "expired")

    def test_proof_and_review(self):
        slot = reserve(self.a.contributor, self.shop.pk, "PG")
        staff = User.objects.create_superuser("reviewer", "r@example.org", "unused")
        for i in range(20):
            product = Product.objects.create(name=f"Rice {i}", slug=f"rice-{i}")
            PriceReport.objects.bulk_create([
                PriceReport(product=product, business=self.shop, user=self.a, price=8,
                            image=f"test/{i}.jpg") for n in range(2)])
            self.assertEqual(progress(slot), i+1)
        self.assertEqual(self.request(self.a, action="submit", id=slot.pk, evidence="no").status_code, 400)
        evidence = "First flyer shared\nSecond ad shared\nThird catalogue shared"
        self.assertEqual(self.request(self.a, action="submit", id=slot.pk, evidence=evidence).status_code, 200)
        self.assertFalse(review(slot.pk, self.a, True))
        self.assertTrue(review(slot.pk, staff, True))
        slot.refresh_from_db()
        self.assertEqual(slot.state, "active")
        self.assertEqual(progress(slot), 0)
        self.assertFalse(Commission.objects.exists())

    def test_internal_pilot_ledger(self):
        from .ledger import sale, subscription
        from .models import SubscriptionAttribution
        from decimal import Decimal

        slot = reserve(self.a.contributor, self.shop.pk, "PG")
        with self.assertRaises(ValueError):
            subscription(slot.pk, "receipt", 99, "PGK")
        slot.state = "active"
        slot.reviewed_at = timezone.now()
        slot.save()
        for _ in range(2):
            row = subscription(slot.pk, "receipt", 99, "PGK")
            self.assertEqual(row.amount, Decimal("49.50"))
        SubscriptionAttribution.objects.update(first_paid=timezone.now()-timedelta(days=366))
        with self.assertRaises(ValueError):
            subscription(slot.pk, "later", 99, "PGK")
        product = Product.objects.create(name="Rice", slug="rice")
        PriceReport.objects.create(product=product, business=self.shop, user=self.a, price=8)
        response = self.request(self.b, action="link", kind="product", id=product.pk)
        self.assertEqual(response.status_code, 200)
        campaign = Campaign.objects.get()
        with self.assertRaises(ValueError):
            sale(campaign, "order", product.pk, self.b.pk, 2, "PGK")
        row = sale(campaign, "order", product.pk, self.a.pk, 2, "PGK")
        self.assertEqual(row.campaign.member.user_id, self.b.pk)
        self.assertIsNone(row.stewardship)
        self.assertEqual(Commission.objects.count(), 2)

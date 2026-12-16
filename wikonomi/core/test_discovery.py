import json
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import RequestFactory, TestCase

from .discovery import discover
from .models import Business, BusinessBranch, PriceReport, Product


class DiscoveryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="explorer")
        self.store = Business.objects.create(name="Market A", slug="market-a")
        self.product = Product.objects.create(name="Brown rice", slug="brown-rice", created_by=self.user)
        self.branch = BusinessBranch.objects.create(
            canonical_business=self.store, name="Boroko", slug="boroko", address="Sample Street",
            latitude=-9.47, longitude=147.18,
        )

    def report(self, **kwargs):
        return PriceReport.objects.create(product=self.product, business=self.store, user=self.user,
                                          price="8.25", currency="PGK", **kwargs)

    def search(self, **params):
        request = RequestFactory().get("/", params)
        request.market_country_code = "PG"
        return discover(request)

    def test_prices(self):
        visible = self.report()
        self.report(marked_for_deletion=True)
        self.report(country_code="AU")
        rows = json.loads(self.search(q="RICE").content)["items"]
        self.assertEqual([r["id"] for r in rows], [visible.pk])
        self.assertIsNone(rows[0]["point"])
        self.assertEqual(rows[0]["price"], "PGK 8.25")

    def test_businesses(self):
        rows = json.loads(self.search(mode="businesses", q="street").content)["items"]
        self.assertEqual(rows[0]["locations"][0]["point"], [-9.47, 147.18])
        BusinessBranch.objects.update(is_active=False)
        self.assertEqual(json.loads(self.search(mode="businesses", q="street").content)["items"], [])

    @patch("core.discovery.PAGE_SIZE", 1)
    def test_paging(self):
        first = self.report()
        second = self.report()
        cursor = json.loads(self.search().content)["next"]
        self.assertEqual(cursor, second.pk)
        page = json.loads(self.search(cursor=cursor).content)
        self.assertIsNone(page["next"])
        self.assertEqual(page["items"][0]["id"], first.pk)

    def test_bad_requests(self):
        for params in ({"q": "x" * 121}, {"cursor": "-1"}, {"mode": "unknown"}):
            self.assertEqual(self.search(**params).status_code, 400)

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

    def test_empty_and_overlapping_branches(self):
        second = BusinessBranch.objects.create(canonical_business=self.store, name="Market",
                                                slug="market", latitude=-9.47, longitude=147.18)
        self.report(business_branch=self.branch)
        self.report(business_branch=second, marked_for_deletion=True)
        rows = json.loads(self.search(mode="map").content)["items"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["point"], rows[1]["point"])
        empty = json.loads(self.search(mode="map", empty="1").content)["items"]
        self.assertEqual([r["id"] for r in empty], [second.pk])
        second.is_active = False
        second.save()
        self.assertFalse(json.loads(self.search(mode="map", empty="1").content)["items"])

    def test_guide_search(self):
        from guides.models import Guide
        guide = Guide.objects.create(title="Saving money", slug="saving", summary="Rice by weight",
                                     organization=self.store)
        Guide.objects.create(title="Rice", slug="removed", marked_for_deletion=True)
        for term in ("rice", "Market A", "saving"):
            rows = json.loads(self.search(mode="guides", q=term).content)["items"]
            self.assertEqual([r["id"] for r in rows], [guide.pk])
            self.assertEqual(rows[0]["url"], "/guides/saving/")

    def test_suggestions_are_scoped(self):
        Business.objects.create(name="Market B", slug="market-b", country_code="AU")
        def names(kind, **params):
            return self.client.get("/v3/api/suggest/", {"kind": kind, **params}, HTTP_CF_IPCOUNTRY="PG").json()["names"]
        self.assertEqual(names("business", q="market"), ["Market A"])
        self.assertEqual(names("branch", store="Market A"), ["Boroko"])
        self.assertEqual(names("branch", store="Market B"), [])
        self.assertEqual(names("product", q="rice"), ["Brown rice"])

    def test_add_business_with_first_location(self):
        response = self.client.post("/add-business/", {
            "name": "Papaya bakery", "branch_name": "Town", "branch_lat": "-9.5", "branch_lng": "147.1",
        })
        self.assertEqual(response.status_code, 302)
        rows = json.loads(self.search(mode="map", q="Papaya", empty="1").content)["items"]
        self.assertEqual(rows[0]["point"], [-9.5, 147.1])

    def test_product_creation_and_edit_rights(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post("/products/new/", {"name": "Tea bags"}).status_code, 302)
        product = Product.objects.get(name="Tea bags")
        url = f"/product/{product.pk}/edit/"
        self.assertEqual(self.client.post(url, {"name": "Tea bags 20 pack"}).status_code, 302)
        self.client.force_login(User.objects.create_user(username="other"))
        self.assertEqual(self.client.post(url, {"name": "Changed"}).status_code, 403)
        product.refresh_from_db()
        self.assertEqual(product.name, "Tea bags 20 pack")

    def test_branch_coverage_counts_distinct_local_products(self):
        def coverage():
            row = json.loads(self.search(mode="map").content)["items"][0]
            location = json.loads(self.search(mode="businesses").content)["items"][0]["locations"][0]
            self.assertEqual(row["priceCount"], location["priceCount"])
            self.assertEqual(row["recorded"], bool(row["priceCount"]))
            return row["priceCount"]

        self.report(business_branch=self.branch, marked_for_deletion=True)
        self.report(business_branch=self.branch, country_code="AU")
        self.assertEqual(coverage(), 0)
        self.report(business_branch=self.branch)
        self.report(business_branch=self.branch)
        self.assertEqual(coverage(), 1)
        for i in range(9):
            self.product = Product.objects.create(name=f"Rice {i}", slug=f"rice-{i}")
            self.report(business_branch=self.branch)
        self.assertEqual(coverage(), 10)

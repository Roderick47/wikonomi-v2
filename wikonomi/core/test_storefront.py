import json

from django.contrib.auth.models import User
from django.test import RequestFactory, TestCase

from .models import Business, PriceReport, Product
from .storefront import catalogue, SubmitPrice


class StorefrontTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="seller")
        self.store = Business.objects.create(name="Market A", slug="market-a")
        self.product = Product.objects.create(name="Brown rice", slug="brown-rice")
        self.factory = RequestFactory()

    def post(self, **overrides):
        data = dict(product_name=self.product.name, business_name=self.store.name,
                    currency="PGK", price="8.75", latitude="-9.46", longitude="147.17")
        request = self.factory.post("/", {**data, **overrides})
        request.market_country_code = "PG"
        request.market_currency = "PGK"
        request.user = self.user
        return SubmitPrice.as_view()(request)

    def test_latest_per_store(self):
        for amount in ("6.50", "8.00"):
            PriceReport.objects.create(product=self.product, business=self.store, user=self.user, price=amount)
        for kind, obj in (("store", self.store), ("product", self.product)):
            request = self.factory.get("/")
            request.market_country_code = "PG"
            items = json.loads(catalogue(request, kind, obj.pk).content)["items"]
            self.assertEqual([item["price"] for item in items], ["PGK 8.00"])

    def test_create(self):
        response = self.post()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(PriceReport.objects.get().user, self.user)

    def test_invalid(self):
        for fields in (dict(price="0"), dict(latitude="91"), dict(currency="USD"),
                       dict(business_name=""), dict(product_name=""), dict(price="bad")):
            self.assertEqual(self.post(**fields).status_code, 400)
        self.assertFalse(PriceReport.objects.exists())

    def test_rollback_missing_location(self):
        response = self.post(product_name="Fresh mango", business_name="Hilltop bakery",
                             latitude="", longitude="")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Product.objects.filter(name="Fresh mango").exists())
        self.assertFalse(Business.objects.filter(name="Hilltop bakery").exists())

    def test_branch_location(self):
        from .models import BusinessBranch
        BusinessBranch.objects.create(canonical_business=self.store, name="Main", slug="main",
                                      latitude=-9.1, longitude=147.1, is_main_branch=True)
        BusinessBranch.objects.create(canonical_business=self.store, name="Boroko", slug="boroko",
                                      latitude=-9.4, longitude=147.2)
        response = self.post(business_location="Boroko")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(PriceReport.objects.get().latitude, -9.4)

    def test_invalid_photo(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        image = SimpleUploadedFile("broken.png", b"invalid", content_type="image/png")
        self.assertEqual(self.post(photos=image).status_code, 400)
        self.assertFalse(PriceReport.objects.exists())

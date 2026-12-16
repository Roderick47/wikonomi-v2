import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from django.test import RequestFactory, SimpleTestCase
from django.urls import path

from .v3 import shell

urlpatterns = [path("v3/", shell, name="v3_shell")]
for name in ("home", "product_list", "business_list", "add_price", "add_business",
             "login", "profile", "my_prices", "notifications", "v3_discover"):
    urlpatterns.append(path(f"{name}/", shell, name=name))


class ShellTests(SimpleTestCase):
    def test_shell(self):
        request = RequestFactory().get("/v3/")
        request.market_country_code = "PG"
        with TemporaryDirectory() as tmp, self.settings(BASE_DIR=Path(tmp), ROOT_URLCONF=__name__):
            self.assertEqual(shell(request).status_code, 503)
            manifest = Path(tmp) / "core/static/v3/manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps({
                "src/shell.tsx": {"file": "assets/app.js", "css": ["assets/app.css"]},
            }))
            for signed_in in (True, False):
                request.user = SimpleNamespace(is_authenticated=signed_in)
                response = shell(request)
                self.assertContains(response, "v3/assets/app.js")
                self.assertContains(response, "v3/assets/app.css")
                self.assertContains(response, '"signedIn": ' + json.dumps(signed_in))
                self.assertIn("no-store", response["Cache-Control"])

    def test_no_writes(self):
        self.assertEqual(shell(RequestFactory().post("/v3/")).status_code, 405)

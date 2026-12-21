from unittest.mock import patch
from django.test import SimpleTestCase, RequestFactory
from .rollout import home


class RolloutTests(SimpleTestCase):
    def setUp(self):
        manifest = patch("pathlib.Path.is_file", return_value=True)
        manifest.start()
        self.addCleanup(manifest.stop)

    def test_single_home(self):
        for path in ("/", "/?classic=1"):
            request = RequestFactory().get(path)
            request.COOKIES["wk_home"] = "classic"
            response = home(request)
            self.assertEqual(response.url, "/v3/")
            self.assertIn("no-store", response["Cache-Control"])

    def test_search(self):
        response = home(RequestFactory().get("/", {"q": "salt & rice"}))
        self.assertEqual(response.url, "/v3/#/explore?q=salt+%26+rice&mode=all")

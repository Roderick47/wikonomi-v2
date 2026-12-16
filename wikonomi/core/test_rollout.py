from unittest.mock import patch

from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import path

from . import rollout


urlpatterns = [
    path("", rollout.home, name="home"),
    path("v3/", lambda request: HttpResponse("app"), name="v3_shell"),
]


@override_settings(ROOT_URLCONF=__name__)
class RolloutTests(SimpleTestCase):
    def test_switch_and_rollback(self):
        factory = RequestFactory()
        response = rollout.preference(factory.post("/", {"home": "v3"}, secure=True))
        self.assertEqual(response.url, "/v3/")
        self.assertTrue(response.cookies[rollout.COOKIE]["secure"])
        req = factory.get("/")
        req.COOKIES[rollout.COOKIE] = "v3"
        redirect = rollout.home(req)
        self.assertEqual(redirect.url, "/v3/")
        self.assertIn("no-store", redirect["Cache-Control"])
        reset = rollout.preference(factory.post("/", {"home": "classic"}))
        self.assertEqual(reset.cookies[rollout.COOKIE]["max-age"], 0)
        self.assertEqual(rollout.preference(factory.get("/")).status_code, 405)

    @patch("core.views.home")
    def test_public_home_and_search_preserved(self, classic):
        classic.side_effect = lambda request: HttpResponse("classic")
        for url in ("/", "/?q=rice", "/?classic=1"):
            request = RequestFactory().get(url)
            if url != "/":
                request.COOKIES[rollout.COOKIE] = "v3"
            self.assertEqual(rollout.home(request).content, b"classic")

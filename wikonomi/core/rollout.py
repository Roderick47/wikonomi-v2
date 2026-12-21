from urllib.parse import urlencode

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .markets import country_options


@never_cache
@require_safe
def home(request):
    # Source-only installations can serve the server-rendered feed before the first build.
    if not (settings.BASE_DIR / "core/static/v3/manifest.json").is_file():
        from .views import home as feed
        return feed(request)
    target = reverse("v3_shell")
    query = request.GET.get("q", "").strip()[:120]
    mode = request.GET.get("mode")
    if query or mode in ("businesses", "prices", "guides"):
        target += "#/explore?" + urlencode({"q": query, "mode": mode or "all"})
    return redirect(target)


@never_cache
@require_safe
def tools(request):
    links = {"Guides": reverse("guides:list"), "Transport": reverse("transport_index:index"),
             "Prices and maps": reverse("v3_shell") + "#/explore?map=1", "Help": reverse("how_to_use")}
    if getattr(settings, "PROMOTIONS_ENABLED", False) or request.user.is_staff:
        links["Specials"] = reverse("promotions:list")
    if request.user.is_authenticated:
        links.update({"Shopping list": reverse("shopping_list"), "Compare baskets": reverse("shopping_list_compare"),
                      "Tracked prices": reverse("my_prices") + "?view=tracked",
                      "Bulk upload": reverse("bulk_upload"), "Contribute": reverse("contribute")})
    else:
        links["Create an account"] = reverse("signup")
    return JsonResponse({
        "links": links, "destination": reverse("choose_market"),
        "countries": [[country["code"], country["name"]] for country in country_options()],
    })

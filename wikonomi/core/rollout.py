"""Keep search, SEO, classic deep links and explicit user preference intact."""

from django.conf import settings
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe
from django.views.decorators.vary import vary_on_cookie

from .markets import country_options

COOKIE = "wk_home"


@vary_on_cookie
def home(request):
    if (request.method in ("GET", "HEAD") and not request.GET
            and request.COOKIES.get(COOKIE) == "v3"):
        response = redirect("v3_shell")
        response["Cache-Control"] = "private, no-store"
        return response
    from .views import home as classic
    return classic(request)


@never_cache
@require_POST
def preference(request):
    choice = request.POST.get("home")
    if choice == "classic":
        response = redirect("home")
        response.delete_cookie(COOKIE, samesite="Lax")
    elif choice == "v3":
        response = redirect("v3_shell")
        response.set_cookie(COOKIE, "v3", max_age=31536000, secure=request.is_secure(),
                            httponly=True, samesite="Lax")
    else:
        return HttpResponseBadRequest("Unknown homepage")
    return response


@never_cache
@require_safe
def tools(request):
    links = {"Guides": reverse("guides:list"), "Transport": reverse("transport_index:index"),
             "Prices and maps": reverse("home") + "?classic=1", "Help": reverse("how_to_use")}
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

"""Opt-in shell. Issue a masked CSRF token for same-origin submissions."""
import json
from pathlib import Path

from django.conf import settings
from django.middleware.csrf import get_token
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


@never_cache
@require_safe
def shell(request):
    manifest = Path(settings.BASE_DIR) / "core/static/v3/manifest.json"
    try:
        entry = json.loads(manifest.read_text(encoding="utf-8"))["src/shell.tsx"]
        script, styles = entry["file"], entry["css"]
    except (OSError, ValueError, KeyError, TypeError):
        return HttpResponse("Preview unavailable. Return to Wikonomi at /.", status=503,
                            content_type="text/plain")

    routes = ("home", "product_list", "business_list", "add_price", "add_business",
              "login", "profile", "my_prices", "notifications", "v3_shell", "v3_discover")
    return HttpResponse(render_to_string("v3_shell.html", {
        "script": "v3/" + script,
        "styles": ["v3/" + style for style in styles],
        "bootstrap": {
            "urls": {name: reverse(name) for name in routes},
            "preferred": request.COOKIES.get("wk_home") == "v3",
            "signedIn": request.user.is_authenticated,
            "csrf": get_token(request),
            "currency": getattr(request, "market_currency", ""),
            "market": getattr(request, "market_country_code", ""),
        },
    }))

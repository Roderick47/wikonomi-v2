"""V3-only install resources. Never pass a request or account data to the offline template."""
import hashlib
import json
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.templatetags.static import static
from django.template.loader import render_to_string
from django.views.decorators.http import require_safe
from PIL import Image, ImageDraw


@require_safe
def manifest(request):
    return JsonResponse({
        "name": "Wikonomi", "short_name": "Wikonomi", "id": "/v3/",
        "start_url": "/v3/", "scope": "/v3/", "display": "standalone",
        "background_color": "#f7f9fc", "theme_color": "#4b2798",
        "icons": [{"src": f"/v3/icon-{size}.png", "sizes": f"{size}x{size}",
                   "type": "image/png"} for size in (192, 512)],
        "shortcuts": [{"name": "Report a price", "url": "/v3/#/post"},
                      {"name": "Earn", "url": "/v3/#/earn"}],
    }, content_type="application/manifest+json")


@lru_cache(maxsize=3)
def brand_icon(size):
    # Geometric W in Wikonomi's brand palette, with antialiased edges.
    image = Image.new("RGB", (1024, 1024), "#4b2798")
    draw = ImageDraw.Draw(image)
    points = [(182, 307), (340, 733), (512, 352), (684, 733), (842, 307)]
    draw.line(points, fill="white", width=104, joint="curve")
    for x, y in points:
        draw.ellipse((x-52, y-52, x+52, y+52), fill="#66d17e" if x == 842 else "white")
    stream = BytesIO()
    image.resize((size, size), Image.Resampling.LANCZOS).save(stream, "PNG")
    return stream.getvalue()


@require_safe
def icon(request, size):
    if size not in (180, 192, 512):
        raise Http404
    return HttpResponse(brand_icon(size), content_type="image/png")


@require_safe
def worker(request):
    root = Path(settings.BASE_DIR) / "core"
    try:
        entry = json.loads((root / "static/v3/manifest.json").read_text())["src/shell.tsx"]
        script = (root / "v3-worker.js").read_text()
    except (OSError, KeyError, ValueError):
        return HttpResponse(status=503)
    assets = [static("v3/" + file) for file in [entry["file"], *entry["css"], *entry.get("assets", [])]]
    fallback = render_to_string("v3_shell.html", {
        "script": "v3/" + entry["file"],
        "styles": ["v3/" + css for css in entry["css"]],
        "bootstrap": {"urls": {"login": "/users/login/", "v3_shell": "/v3/"},
                      "offline": True, "signedIn": False, "csrf": "", "currency": "", "market": ""},
    })
    payload = json.dumps({"assets": assets, "html": fallback})
    version = hashlib.sha256((payload + script).encode()).hexdigest()[:20]
    return HttpResponse(f"const build = {payload}, version = 'wk-v3-{version}';\n" + script,
                        content_type="application/javascript", headers={"Cache-Control": "no-cache"})

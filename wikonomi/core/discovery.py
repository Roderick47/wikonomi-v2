"""Read-only discovery for the opt-in React interface."""
from django.db.models import Exists, OuterRef, Prefetch, Q
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import Business, BusinessBranch, PriceReport

PAGE_SIZE = 24


def point(row):
    lat, lng = row.latitude, row.longitude
    if lat is not None and lng is not None and -90 <= lat <= 90 and -180 <= lng <= 180:
        return [lat, lng]
    return None


def prices(code, term):
    reports = PriceReport.objects.filter(country_code=code, marked_for_deletion=False)
    if term:
        reports = reports.filter(
            Q(product__name__icontains=term) | Q(business__name__icontains=term)
            | Q(business_branch__name__icontains=term, business_branch__country_code=code,
                business_branch__is_active=True)
        )
    return reports.select_related("business", "business_branch", "product")


def price_item(report):
    branch = report.business_branch
    store = report.business.name if report.business else ""
    if branch and branch.is_active and branch.country_code == report.country_code:
        store = " · ".join(filter(None, (store, branch.name)))
    return {
        "id": report.pk, "title": report.product.name, "detail": store,
        "productId": report.product_id, "businessId": report.business_id,
        "productUrl": reverse("product_detail", args=[report.product_id]),
        "point": point(report), "url": reverse("price_detail", args=[report.pk]),
        "price": f"{report.currency} {report.price:,.2f}",
        "date": report.observed_at.isoformat(), "stale": report.is_stale,
    }


def businesses(code, term):
    branches = BusinessBranch.objects.filter(country_code=code, is_active=True)
    local = branches.filter(canonical_business_id=OuterRef("pk"))
    stores = Business.objects.filter(Q(country_code=code) | Exists(local))
    if term:
        match = Q(name__icontains=term) | Q(address__icontains=term)
        stores = stores.filter(Q(name__icontains=term) | Exists(local.filter(match)))
        branches = branches.filter(Q(canonical_business__name__icontains=term) | match)
    return stores.prefetch_related(Prefetch(
        "branches", queryset=branches.order_by("-is_main_branch", "pk"), to_attr="locations"
    ))


def business_item(store):
    return {
        "id": store.pk, "title": store.name, "url": reverse("business_detail", args=[store.pk]),
        "locations": [{"name": branch.name, "address": branch.address, "point": point(branch)}
                      for branch in store.locations],
    }


@never_cache
@require_safe
def discover(request):
    term = request.GET.get("q", "").strip()
    mode = request.GET.get("mode", "prices")
    try:
        cursor = int(request.GET["cursor"]) if "cursor" in request.GET else None
        if cursor is not None and not 0 < cursor < 2**63:
            raise ValueError
    except ValueError:
        return JsonResponse({"error": "Invalid cursor"}, status=400)
    if mode not in ("prices", "businesses") or len(term) > 120:
        return JsonResponse({"error": "Invalid search"}, status=400)
    code = request.market_country_code
    query, serialize = (prices, price_item) if mode == "prices" else (businesses, business_item)
    rows = query(code, term).order_by("-pk")
    if mode == "prices":
        rows = rows.only(
            "product__name", "business__name", "business_branch__name", "business_branch__country_code",
            "business_branch__is_active", "price", "currency", "latitude", "longitude",
            "country_code", "updated_at", "observed_at",
        )
    else:
        rows = rows.only("name")
    if cursor is not None:
        rows = rows.filter(pk__lt=cursor)
    batch = list(rows[:PAGE_SIZE + 1])
    return JsonResponse({
        "items": [serialize(row) for row in batch[:PAGE_SIZE]],
        "next": batch[PAGE_SIZE - 1].pk if len(batch) > PAGE_SIZE else None,
    })

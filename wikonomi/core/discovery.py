"""Read-only discovery for the Wikonomi interface."""
from django.db.models import Count, Exists, OuterRef, Prefetch, Q, Subquery
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from guides.models import Guide
from .models import Business, BusinessBranch, PriceReport, Product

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


def local_branches(code):
    visible = prices(code, "").filter(business_branch_id=OuterRef("pk"))
    # Price history should not make one product look like a full catalogue.
    counts = visible.order_by().values("business_branch_id").annotate(
        total=Count("product_id", distinct=True)
    ).values("total")
    return BusinessBranch.objects.filter(country_code=code, is_active=True).annotate(
        price_count=Coalesce(Subquery(counts), 0)
    )


def businesses(code, term):
    branches = local_branches(code)
    local = branches.filter(canonical_business_id=OuterRef("pk"))
    stores = Business.objects.filter(Q(country_code=code) | Exists(local))
    if term:
        match = Q(name__icontains=term) | Q(address__icontains=term)
        stores = stores.filter(Q(name__icontains=term) | Exists(local.filter(match)))
        branches = branches.filter(Q(canonical_business__name__icontains=term) | match)
    return stores.annotate(recorded=Exists(prices(code, "").filter(business_id=OuterRef("pk")))).prefetch_related(Prefetch(
        "branches", queryset=branches.order_by("-is_main_branch", "pk"), to_attr="locations"
    ))


def business_item(store):
    return {
        "id": store.pk, "title": store.name, "url": reverse("business_detail", args=[store.pk]),
        "recorded": store.recorded,
        "locations": [{"id": branch.pk, "priceCount": branch.price_count, "recorded": branch.price_count > 0, "name": branch.name, "address": branch.address, "point": point(branch)}
                      for branch in store.locations],
    }


def guides(code, term):
    rows = Guide.objects.filter(marked_for_deletion=False).filter(
        Q(organization=None) | Q(organization__in=businesses(code, "").values("pk"))
    ).select_related("category", "organization")
    if term:
        rows = rows.filter(Q(title__icontains=term) | Q(summary__icontains=term)
                           | Q(organization__name__icontains=term) | Q(category__name__icontains=term))
    return rows


def guide_item(row):
    return {"id": row.pk, "title": row.title, "summary": row.summary[:240],
            "detail": " · ".join(x.name for x in (row.organization, row.category) if x),
            "url": reverse("guides:detail", args=[row.slug])}


def map_rows(code, term):
    rows = local_branches(code).filter(latitude__range=(-90, 90), longitude__range=(-180, 180))
    if term:
        rows = rows.filter(Q(canonical_business__name__icontains=term)
                           | Q(name__icontains=term) | Q(address__icontains=term))
    return rows.select_related("canonical_business").only(
        "canonical_business__name", "name", "latitude", "longitude", "address")


def map_item(row):
    return {"id": row.pk, "store": row.canonical_business_id, "title": row.canonical_business.name,
            "branch": row.name, "address": row.address, "priceCount": row.price_count,
            "recorded": row.price_count > 0, "point": point(row)}


@never_cache
@require_safe
def suggestions(request):
    kind = request.GET.get("kind")
    term = request.GET.get("q", "").strip()[:255]
    code = request.market_country_code
    if kind == "business":
        rows = Business.objects.filter(country_code=code)
    elif kind == "branch":
        rows = local_branches(code).filter(canonical_business__name__iexact=request.GET.get("store", "")[:255])
    elif kind == "product":
        rows = Product.objects.all()
    else:
        return JsonResponse({"error": "Unknown field"}, status=400)
    names = rows.filter(name__icontains=term).order_by("name").values_list("name", flat=True).distinct()[:12]
    return JsonResponse({"names": list(names)})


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
    if mode not in ("prices", "businesses", "guides", "map") or len(term) > 120:
        return JsonResponse({"error": "Invalid search"}, status=400)
    code = request.market_country_code
    query, serialize = {
        "prices": (prices, price_item), "businesses": (businesses, business_item),
        "guides": (guides, guide_item), "map": (map_rows, map_item),
    }[mode]
    limit = 500 if mode == "map" else PAGE_SIZE
    rows = query(code, term).order_by("-pk")
    if mode == "prices":
        rows = rows.only(
            "product__name", "business__name", "business_branch__name", "business_branch__country_code",
            "business_branch__is_active", "price", "currency", "latitude", "longitude",
            "country_code", "updated_at", "observed_at",
        )
    elif mode == "businesses":
        rows = rows.only("name")
    elif mode == "map" and request.GET.get("empty") == "1":
        rows = rows.filter(price_count=0)
    if cursor is not None:
        rows = rows.filter(pk__lt=cursor)
    batch = list(rows[:limit + 1])
    return JsonResponse({
        "items": [serialize(row) for row in batch[:limit]],
        "next": batch[limit - 1].pk if len(batch) > limit else None,
    })


@require_safe
def categories(request):
    from categories.models import Category
    return JsonResponse({"categories": [
        {"id": row.pk, "name": row.name, "children": [
            {"id": sub.pk, "name": sub.name} for sub in row.subcategories.all()
        ]} for row in Category.objects.prefetch_related("subcategories")
    ]})

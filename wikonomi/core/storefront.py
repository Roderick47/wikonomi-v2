"""V3 catalogue reads and a JSON adapter for the existing price form."""
from uuid import UUID

from django.db import transaction
from earn.models import DraftReceipt
from django.db.models import F, Window
from django.db.models.functions import RowNumber
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .discovery import businesses, business_item, price_item, prices
from .models import Product
from .views import PriceReportCreateView


@never_cache
@require_safe
def catalogue(request, kind, pk):
    if not 0 < pk < 2**63:
        return JsonResponse({"error": "Unknown listing"}, status=404)
    try:
        page = int(request.GET.get("page", "1"))
        if not 1 <= page <= 10000:
            raise ValueError
    except ValueError:
        return JsonResponse({"error": "Invalid page"}, status=400)
    code = request.market_country_code
    reports = prices(code, "")
    if kind == "store":
        obj = get_object_or_404(businesses(code, ""), pk=pk)
        reports = reports.filter(business=obj)
        info = business_item(obj)
        from django.utils import timezone
        from earn.models import Stewardship
        from earn.services import OPEN
        slot = Stewardship.objects.filter(store=obj, state__in=OPEN, due__gt=timezone.now()).first()
        info["availability"] = (
            "Outside your market" if obj.country_code != code else
            "Open" if not slot else
            "Steward in place" if slot.reviewed_at else "Reserved"
        )
        info["description"] = obj.details or ""
        image = obj.image
        term = request.GET.get("q", "").strip()[:120]
        if term:
            reports = reports.filter(product__name__icontains=term)
    else:
        reports = reports.filter(product_id=pk)
        obj = get_object_or_404(Product.objects.filter(pk__in=reports.values("product_id")), pk=pk)
        info = {"title": obj.name, "description": obj.description,
                "url": reverse("product_detail", args=[pk]), "locations": []}
        image = obj.display_image

    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        if kind == "store":
            info["editUrl"] = reverse("business_edit", args=[pk])
        elif user.is_staff or obj.created_by_id == user.pk:
            info["editUrl"] = reverse("edit_product", args=[pk])

    # A previous lower observation must never replace the newest report at a branch.
    latest = reports.annotate(position=Window(
        expression=RowNumber(),
        partition_by=[F("product_id"), F("business_id"), F("business_branch_id"), F("currency")],
        order_by=[F("observed_at").desc(), F("pk").desc()],
    )).filter(position=1)
    if kind == "store":
        latest = latest.order_by("product__name", "pk").prefetch_related("product__catalog_images")
    else:
        latest = latest.order_by("currency", "price", "pk")
    start = (page - 1) * 20
    rows = list(latest[start:start + 21])
    items = []
    for row in rows[:20]:
        photo = None
        if kind == "store":
            image_record = row.product.primary_catalog_image
            photo = (image_record.thumbnail or image_record.display_image) if image_record else row.product.image
        branch = row.business_branch
        branch_name = branch.name if branch and branch.is_active and branch.country_code == code else ""
        items.append({"branch": branch_name, **price_item(row), "business": row.business.name if row.business else "",
                      "image": photo.url if photo else None})
    return JsonResponse({**info, "image": image.url if image else None,
                         "items": items, "more": len(rows) > 20})


class SubmitPrice(PriceReportCreateView):
    http_method_names = ["post"]

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        for key in ("product_name", "business_name"):
            if not 1 <= len(request.POST.get(key, "").strip()) <= 255:
                return JsonResponse({"error": "Enter a product and store name (up to 255 characters each)."}, status=400)
        if request.POST.get("currency") != request.market_currency:
            return JsonResponse({"error": "Market changed. Reload before posting."}, status=400)
        receipt = None
        if request.POST.get("draft_token"):
            try:
                token = UUID(request.POST["draft_token"])
            except ValueError:
                return JsonResponse({"error": "Invalid draft identifier."}, status=400)
            receipt, created = DraftReceipt.objects.get_or_create(token=token)
            if not created:
                return JsonResponse({"error": "This draft was already submitted. Check recent reports."}, status=409)
        response = super().post(request, *args, **kwargs)
        if response.status_code != 302:
            transaction.set_rollback(True)
            return response
        if receipt:
            receipt.report = self.object
            receipt.save(update_fields=["report"])
        return JsonResponse({"url": reverse("price_detail", args=[self.object.pk]),
                             "productId": self.object.product_id}, status=201)

    def _apply_business_default_location(self, form, business):
        branch = form.instance.business_branch
        if branch and self.request.POST.get("business_location", "").strip():
            if not branch.is_active or branch.country_code != self.request.market_country_code:
                form.add_error(None, "Choose an active branch in this market.")
                return False
            if branch.latitude is not None and branch.longitude is not None:
                form.instance.latitude, form.instance.longitude = branch.latitude, branch.longitude
            elif form.instance.latitude is None or form.instance.longitude is None:
                form.add_error(None, "Choose the branch location on the map or use GPS.")
                return False
            return True
        return super()._apply_business_default_location(form, business)

    def form_valid(self, form):
        data = form.cleaned_data
        if data["price"] <= 0:
            form.add_error("price", "Enter a positive price.")
        lat, lng = data["latitude"], data["longitude"]
        if (lat, lng) != (None, None) and not (
                lat is not None and lng is not None and -90 <= lat <= 90 and -180 <= lng <= 180):
            form.add_error(None, "Check the store coordinates.")
        if form.errors:
            return self.form_invalid(form)
        return super().form_valid(form)

    def form_invalid(self, form):
        messages = [str(msg) for errors in form.errors.values() for msg in errors]
        safe = ["Could not save the price. Please check the details." if msg.startswith("An error occurred:")
                else msg for msg in messages]
        return JsonResponse({"error": " ".join(safe)}, status=400)

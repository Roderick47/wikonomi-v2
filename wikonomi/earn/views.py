
from django.db import transaction
from django.db.models import Count, F, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from core.discovery import businesses, prices
from core.models import Business, Notification
from .academy import LESSONS
from .models import Campaign, Commission, Completion, Contributor, Stewardship
from .services import OPEN, evidence, progress, reserve, target


def link(campaign):
    return reverse("earn_link", args=[campaign.token])


def dashboard(member, market):
    now = timezone.now()
    done = set(Completion.objects.filter(member=member).values_list("lesson", flat=True)) if member else set()
    lessons = [{"key": key, "name": name, "text": text, "question": question,
                "options": options, "mission": mission, "done": key in done}
               for key, name, text, question, options, _, mission in LESSONS]
    result = {"lessons": lessons, "code": str(member) if member else None, "slots": [],
              "links": [], "records": [], "xp": 50 * sum(item["done"] for item in lessons)}
    if member:
        counts = evidence(member.user_id, OuterRef("store_id"), OuterRef("store__country_code"),
                          Coalesce(OuterRef("reviewed_at"), OuterRef("started")), OuterRef("due"))
        counts = counts.order_by().values("business_id").annotate(n=Count("product_id", distinct=True))
        slots = Stewardship.objects.filter(member=member, due__gt=now, state__in=OPEN).select_related(
            "store").annotate(products=Coalesce(Subquery(counts.values("n")), 0))
        result["slots"] = [
            {"id": s.pk, "store": s.store_id, "name": s.store.name, "state": s.state,
             "due": s.due.isoformat(), "count": s.products, "goal": target(s),
             "renewal": bool(s.reviewed_at)} for s in slots
        ]
        campaigns = Campaign.objects.filter(member=member, market=market).select_related("store", "product")
        result["links"] = [{"name": (c.store or c.product).name, "link": link(c), "visits": c.visits}
                           for c in campaigns.order_by("-created")[:20]]
        ledger = Commission.objects.filter(Q(campaign__member=member) | Q(stewardship__member=member))
        result["records"] = [{"type": "Referral" if r.campaign_id else "Subscription",
                              "value": f"{r.currency} {r.amount:.2f}"} for r in ledger.order_by("-recorded")[:20]]
    return result


def number(value):
    if not value.isascii() or not value.isdigit() or len(value) > 19 or not 0 < int(value) < 2**63:
        raise ValueError("Invalid selection.")
    return int(value)


@never_cache
@require_http_methods(["GET", "POST"])
def earn(request):
    user = request.user
    member = Contributor.objects.get(user=user) if user.is_authenticated else None
    market = request.market_country_code
    if request.method == "GET":
        return JsonResponse(dashboard(member, market))
    data = request.POST
    action = data.get("action")
    if action == "lesson":
        lesson = next((row for row in LESSONS if row[0] == data.get("key")), None)
        if not lesson or str(lesson[5]) != data.get("choice"):
            return JsonResponse({"error": "Try again. Check the lesson above."}, status=400)
        if member:
            with transaction.atomic():
                Contributor.objects.select_for_update().get(pk=member.pk)
                _, created = Completion.objects.get_or_create(member=member, lesson=lesson[0])
                keys = [row[0] for row in LESSONS]
                if created and Completion.objects.filter(member=member, lesson__in=keys).count() == len(keys):
                    Notification.objects.create(user=user, target_url="/v3/#/earn",
                                                message="Marketing academy complete. Explore your next mission in Earn.")
        return JsonResponse({"correct": True})
    if not member:
        return JsonResponse({"error": "Sign in to continue."}, status=403)
    try:
        pk = number(data.get("id", ""))
        if action == "link":
            if data.get("kind") == "store" and businesses(market, "").filter(pk=pk).exists():
                field = "store_id"
            elif data.get("kind") == "product" and prices(market, "").filter(product_id=pk).exists():
                field = "product_id"
            else:
                raise ValueError("This listing is unavailable in your market.")
            campaign, _ = Campaign.objects.get_or_create(member=member, market=market, **{field: pk})
            return JsonResponse({"link": link(campaign)})
        if action == "reserve":
            reserve(member, pk, market)
        elif action in ("release", "submit"):
            with transaction.atomic():
                slot = Stewardship.objects.select_for_update().get(
                    pk=pk, member=member, state__in=OPEN, due__gt=timezone.now())
                if action == "release":
                    slot.state = "released"
                else:
                    evidence = data.get("evidence", "").strip()
                    lines = {x.strip().casefold() for x in evidence.splitlines() if len(x.strip()) >= 10}
                    if len(evidence) > 2000 or len(lines) < (1 if slot.reviewed_at else 3):
                        raise ValueError("Describe each promotion on a separate line, at least ten characters each.")
                    if slot.state == "review" or progress(slot) < target(slot):
                        raise ValueError("Check your progress before submitting.")
                    slot.evidence = evidence
                    slot.state = "review"
                slot.save(update_fields=["state", "evidence"])
        else:
            raise ValueError("Unknown action.")
    except (Business.DoesNotExist, Stewardship.DoesNotExist):
        return JsonResponse({"error": "Store or reservation unavailable."}, status=404)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    return JsonResponse({"ok": True})


@never_cache
@require_GET
def follow(request, token):
    campaign = get_object_or_404(Campaign.objects.select_related("member"), token=token)
    if campaign.store_id:
        get_object_or_404(businesses(campaign.market, ""), pk=campaign.store_id)
        url = reverse("business_detail", args=[campaign.store_id])
    else:
        if not prices(campaign.market, "").filter(product_id=campaign.product_id).exists():
            return JsonResponse({"error": "Listing unavailable"}, status=404)
        url = reverse("product_detail", args=[campaign.product_id])
    if getattr(request.user, "pk", None) != campaign.member.user_id:
        now = int(timezone.now().timestamp())
        recent = {k: v for k, v in request.session.get("wk_visits", {}).items() if now - v < 86400}
        key = str(token)
        if key not in recent:
            Campaign.objects.filter(pk=campaign.pk).update(visits=F("visits") + 1)
            recent[key] = now
            request.session["wk_visits"] = dict(list(recent.items())[-40:])
        request.session["wk_referral"] = {"token": key, "at": now}
    return redirect(url)

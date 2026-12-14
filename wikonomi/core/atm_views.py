import json
from datetime import timedelta
from pathlib import Path

from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods

from .markets import request_country_code
from .models import ATMStatus, OSMPlace
from .osm_sync import site

SITES = json.loads((Path(__file__).parent / 'static/core/png_atms.json').read_text(
    encoding='utf-8'))['locations']


def current_sites():
    rows = OSMPlace.objects.filter(kind='atm').values_list('published',flat=True)
    return [site(p) for p in rows if p] or SITES


def observation(record):
    if record is None:
        return None
    expiry = record.reported_at + timedelta(hours=1)
    fresh = expiry > timezone.now()
    return {
        'reported': record.reported_at.isoformat(),
        'expires': expiry.isoformat(),
        'service': record.service if fresh else 'unknown',
        'cash': record.cash if fresh else 'unknown',
    }


@never_cache
@csrf_protect
@require_http_methods(['GET', 'POST'])
def atms(request):
    if request_country_code(request) != 'PG':
        return JsonResponse({'locations': []}, status=404)
    locations = current_sites()
    ids = {s['id'] for s in locations}
    if request.method == 'GET':
        reports = ATMStatus.objects.in_bulk(ids)
        return JsonResponse({'locations': [
            dict(site, report=observation(reports.get(site['id']))) for site in locations
        ]})
    if not request.user.is_authenticated or not request.user.is_active:
        return JsonResponse({'error': 'Sign in to report.'}, status=403)
    ref = request.POST.get('id')
    service = request.POST.get('service')
    cash = request.POST.get('cash')
    if (ref not in ids or service not in ('working', 'offline', 'unknown')
            or cash not in ('available', 'empty', 'unknown')
            or (service == 'unknown' and cash == 'unknown')
            or (service == 'offline' and cash != 'unknown')):
        return JsonResponse({'error': 'Choose a valid observation.'}, status=400)
    if not cache.add(f'atm-report:{request.user.pk}:{ref}', True, timeout=60):
        return JsonResponse({'error': 'Wait a minute before reporting again.'}, status=429)
    report, _ = ATMStatus.objects.update_or_create(
        osm_id=ref, defaults={'service': service, 'cash': cash})
    return JsonResponse({'report': observation(report)})



@require_http_methods(['GET'])
def osm_export(request):
    return JsonResponse({
        'credit':'© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright',
        'locations':[p for p in OSMPlace.objects.values_list('published',flat=True) if p],
    })

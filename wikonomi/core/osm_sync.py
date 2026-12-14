"""Idempotent import. Never remove a listing or edit community names and prices."""
import json
import math
import re
from collections import defaultdict, Counter
from difflib import SequenceMatcher
from pathlib import Path

from django.db import transaction
from django.utils.text import slugify

from .models import Business, BusinessBranch, PriceReport, OSMPlace

DATA = Path(__file__).parent / 'static/core'


def norm(s):
    return re.sub('[^a-z0-9]', '', s.lower().replace('&','and').replace('limited','ltd'))


def distance(a,b):
    return math.hypot(a['lat']-b['lat'],a['lng']-b['lng'])*110000


def site(p):
    return dict(id=p['ref'],label=p['name'],lat=p['lat'],lng=p['lng'],bank=p['bank'],
                host=p['host'],sources=p.get('sources',[p['ref']]))


def seed():
    branches = {b.slug:b for b in BusinessBranch.objects.filter(country_code='PG',slug__startswith='pg-osm-')}
    places = []
    for ref,name,lat,lng,category,address in json.loads((DATA/'png_osm_20261210.json').read_text()):
        branch = branches.get('pg-osm-'+ref)
        if branch:
            p = dict(ref=ref,name=name,lat=lat,lng=lng,category=category,address=address,kind='business')
            places.append(OSMPlace(key='business:'+ref,kind='business',published=p,
                                   name=name,branch=branch,status='live'))
    for s in json.loads((DATA/'png_atms.json').read_text())['locations']:
        p = dict(s,ref=s['id'],name=s['label'],kind='atm',category='atm',address='')
        places.append(OSMPlace(key='atm:'+p['ref'],kind='atm',published=p,
                               name=p['name'] or p['bank'],status='live'))
    OSMPlace.objects.bulk_create(places,ignore_conflicts=True,batch_size=250)


class Index:
    def __init__(self,places):
        self.cells = defaultdict(list)
        self.names = {norm(n) for n in Business.objects.filter(country_code='PG').values_list('name',flat=True)}
        for p in places:
            if p.kind=='atm' and p.published:
                self.add(p.published)
        for qs,key in [(BusinessBranch.objects,'canonical_business'),(PriceReport.objects,'business')]:
            for lat,lng,name in qs.filter(country_code='PG',latitude__isnull=False,longitude__isnull=False).values_list(
                    'latitude','longitude',key+'__name').distinct().iterator():
                if name and math.isfinite(lat) and math.isfinite(lng):
                    self.add(dict(lat=lat,lng=lng,name=name,kind='business'))

    def add(self,p):
        self.cells[p['kind'],int(p['lat']*500),int(p['lng']*500)].append(p)
        if p['kind']=='business':
            self.names.add(norm(p['name']))

    def check(self,p):
        x,y = int(p['lat']*500),int(p['lng']*500)
        name = norm(p['name'])
        for i in range(x-1,x+2):
            for j in range(y-1,y+2):
                for other in self.cells[p['kind'],i,j]:
                    d = distance(p,other)
                    if p['kind']=='atm':
                        if d < 80 and (p['bank']==other['bank'] or 'Unknown' in (p['bank'],other['bank'])):
                            return f"Possible duplicate of {other['bank']} ATM {other['ref']} ({d:.0f} m)"
                    elif d < 180:
                        n = norm(other['name'])
                        if d < 5 or (min(len(n),len(name))>=3 and (name in n or n in name)) or SequenceMatcher(None,n,name).ratio()>=.7:
                            return f"Near {other['name'][:150]} ({d:.0f} m)"
        if p['kind']=='business' and name in self.names:
            return 'Same name elsewhere. Check branch ownership'
        if p['kind']=='business':
            # Records previously matched to local listings under different spellings.
            if p['ref'] in {'n4597725789','n4821986522','n12822681223','n12822681295',
                    'n12823179553','n12823639410','w750971732','w812668866','w898529993',
                    'w956455009','w956455011','w956455020','w956455019','w957255137'}:
                return 'Previously matched to local listing'
            if p['category'] in ('studio','sports_centre','theatre','conference_centre','marina') or ';' in p['name']:
                return 'Check venue or multiple businesses'
            if p['name'].lower() in ('barge ramp','tawali diving beach','nsk haus','cphl','training center','raun haus','backstage','zifasing aid post','cs pistol range','camp services and travel office'):
                return 'Check commercial use'
            if p.get('review') and not p.get('private') and re.search(
                    r' (?:(?:ltd|limited)\.?|hotel|resort|hardware|supermarket|bakery|tyres|auto parts|trading|enterprises|logistics|transport|motors|restaurant|pharmacy|foods|stationery|freight management)$',
                    p['name'], re.I):
                return ''
        if p.get('review'):
            return 'Check inferred type, operator or building'
        return ''


def publish(place,p):
    if p['kind']=='business':
        if place.published:
            if not place.branch_id:
                raise ValueError('Original branch was removed')
            branch = BusinessBranch.objects.select_for_update().get(pk=place.branch_id,country_code='PG')
            old = place.published
            if (not branch.is_active or branch.slug!='pg-osm-'+p['ref'] or
                (branch.latitude,branch.longitude)!=(old['lat'],old['lng']) or
                (branch.address or '')!=old['address']):
                raise ValueError('Local edits protected. Reconcile the branch manually')
            if norm(old['name'])!=norm(p['name']):
                raise ValueError('Name changed. Check the existing business manually')
            if branch.name == (old['address'] or f"{old['lat']:.4f}, {old['lng']:.4f}"):
                branch.name = p['address'] or f"{p['lat']:.4f}, {p['lng']:.4f}"
            branch.latitude,branch.longitude,branch.address = p['lat'],p['lng'],p['address']
            branch.save(update_fields=['latitude','longitude','address','name'])
        else:
            business,_ = Business.objects.get_or_create(country_code='PG',name=p['name'],defaults={
                'slug':(slugify(p['name'])[:24] or 'place')+'-osm-'+p['ref'],
                'details':p['category'].replace('_',' ').capitalize()+' · Unverified listing from © OpenStreetMap contributors (ODbL).'})
            place.branch = BusinessBranch.objects.create(canonical_business=business,country_code='PG',
                slug='pg-osm-'+p['ref'],name=p['address'] or f"{p['lat']:.4f}, {p['lng']:.4f}",
                address=p['address'],latitude=p['lat'],longitude=p['lng'],is_active=True)
    place.published = p
    place.proposed = {}
    place.status,place.reason = 'live',''


@transaction.atomic
def reconcile(rows, mode):
    counts = Counter()
    if mode=='initial':
        seed()
    places = OSMPlace.objects.select_for_update().in_bulk()
    aliases = {ref:p.key for p in places.values() if p.kind=='atm' for ref in p.published.get('sources',[])}
    index = Index(places.values())
    seen = set()
    for p in rows:
        key = p['kind']+':'+p['ref']
        if p['kind']=='atm' and aliases.get(p['ref'],key)!=key:
            seen.add(aliases[p['ref']])
            continue
        if key in seen:
            continue
        seen.add(key)
        place = places.get(key) or OSMPlace(key=key,kind=p['kind'])
        old = place.published
        if place.status=='ignored' and mode!='single':
            continue
        if old:
            if old.get('sources'):
                p = dict(p,sources=old['sources'])
            shift = distance(p,old)
            renamed = norm(old['name'])!=norm(p['name'])
            changed = any(old.get(k)!=p.get(k) for k in ('bank','host','address','category'))
            if shift < (3 if p['ref'][0]=='n' else 35) and not renamed and not changed:
                if place.status=='review':
                    place.status,place.reason,place.proposed='live','',{}
                    place.save()
                counts['unchanged']+=1
                continue
            reason = 'Check name, operator, type or move' if renamed or changed or shift>75 or p['ref'][0]!='n' or p.get('review') else ''
        else:
            reason = index.check(p)
        if mode=='single' and not reason:
            reason = 'Confirm requested location'
        place.name = p['name'] or p.get('bank','ATM')
        if not reason:
            try:
                publish(place,p)
            except ValueError as e:
                reason = str(e)
        if reason:
            if place.status=='review' and place.reason==reason and place.proposed==p:
                counts['pending']+=1
                continue
            place.status,place.reason,place.proposed='review',reason,p
            counts['review']+=1
        else:
            index.add(p)
            counts['updated' if old else 'added_'+p['kind']]+=1
        place.save()
    if mode=='full':
        for key,place in places.items():
            if place.published and key not in seen and place.status=='live':
                place.status,place.reason='review','Absent from full extract. Check before retiring'
                place.save()
                counts['missing']+=1
    return dict(counts)

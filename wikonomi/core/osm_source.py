"""PNG OSM input adapters. Object types are part of the stable source ID."""
import re
import tempfile
from pathlib import Path

import requests

PBF = 'https://download.geofabrik.de/australia-oceania/papua-new-guinea-latest.osm.pbf'
API = 'https://overpass-api.de/api/interpreter'
MIRROR = 'https://overpass.private.coffee/api/interpreter'
HEADERS = {'User-Agent': 'WikonomiPNG/1.0 (+https://www.wikonomi.com/)'}
TYPES = {'n': 'node', 'w': 'way', 'r': 'relation'}
GROUPS = {
    'amenity': 'marketplace restaurant fuel bank fast_food bar cafe pharmacy nightclub car_rental car_wash pub bureau_de_change ice_cream cinema food_court dentist veterinary casino money_transfer doctors studio conference_centre dive_centre driving_school internet_cafe language_school theatre coworking_space car_sharing vehicle_inspection money_lender',
    'tourism': 'guest_house hotel motel hostel camp_site apartment chalet resort',
    'leisure': 'fitness_centre resort bowling_alley golf_course sports_centre marina amusement_arcade beach_resort',
    'building': 'supermarket retail hotel kiosk commercial industrial office warehouse factory manufacture night_club',
    'healthcare': 'doctor pharmacy optometrist laboratory dentist physiotherapist',
    'landuse': 'commercial retail industrial',
    'man_made': 'works',
}
PATTERN = r'\b(?:ATM|cash machine|cashpoint)\b'
TRADE = r'\b(?:limited|ltd|shop|store|supermarket|pharmacy|hardware|hotel|motel|restaurant|mart|trading|wholesale|bakery|cafe|tavern|barber|motors|auto parts|stationery|guest house|service station|barbershop|laundry|resort|boutique|enterprises)\b'
KEYS = ['shop','office','craft','industrial', *GROUPS, 'atm','name','name:en','brand','operator']


def clean(value):
    return ' '.join(str(value or '').split())[:240] if not re.search(r'[<>\x00]', str(value)) else ''


def classify(ref, lat, lng, t, mode='all', single=False):
    if not (140.8 < lng < 156.1 and -12 < lat < 0 and t.get('addr:country','PG').upper() == 'PG'):
        return
    if any(t.get(k,'no') not in ('no','false','0') for k in ('abandoned','disused','demolished','construction','vacant','razed')):
        return
    name = clean(t.get('name') or t.get('name:en'))
    brand = clean(t.get('brand') or t.get('operator'))
    if re.search(r'\b(closed|vacant|abandoned|disused|demolished)\b', name, re.I):
        return
    address = ', '.join(dict.fromkeys(clean(t[k]) for k in ('addr:street','addr:suburb','addr:city') if t.get(k)))[:240]
    point = dict(ref=ref,lat=round(lat,6),lng=round(lng,6),address=address)
    atm = 'atm' in t.get('amenity','').lower().split(';')
    host = t.get('atm','').lower() in ('yes','true','1','24/7') or bool(re.fullmatch(r'[1-9][0-9]{0,3}',t.get('atm','')))
    if mode != 'business' and (atm or host or re.search(PATTERN, name, re.I)):
        bank = 'Unknown'
        labels = ' '.join([name,brand,clean(t.get('operator')),clean(t.get('atm:operator'))])
        for regex, label in [(r'\bBSP\b|bank (of )?south pacific','BSP'),(r'\bKina\b','Kina Bank'),('Westpac','Westpac'),(r'\bANZ\b','ANZ')]:
            if re.search(regex, labels, re.I):
                bank = label
                break
        yield dict(point,kind='atm',name=name,bank=bank,host=not atm,category='atm',review=not (atm or host))
    if mode == 'atm' or atm or re.search(PATTERN,name,re.I):
        return
    category = ''
    for k in ['shop','craft','office','industrial',*GROUPS]:
        v = t.get(k,'').lower().split(';')[0]
        if v in ('','no','vacant','empty','disused','closed','construction','government','ngo','diplomatic','religion','educational_institution','research','quango','association'):
            continue
        if k not in GROUPS or v in GROUPS[k].split():
            category = clean(v)
            break
    if not category and not ((single or re.search(TRADE,name,re.I)) and not any(k in t for k in ('highway','waterway','place','boundary','railway'))):
        return
    label = name or brand
    if len(label)<2 or not any(c.isalpha() for c in label):
        return
    if label.lower() in ('gym','private doctor','kai bar','workout room','tung tung tung sahur','store','shop','market','trade store','supermarket','kiosk','restaurant','bank','hotel','bar','pharmacy','guest house','unknown','unnamed','no name','atm','fuel','fuel station','canteen','mini market','tucker box','barber','hardware','bakery','general store','clothing shop','fruit market','buai market','car wash','fast food','pub','motel','local market','kaibar'):
        return
    yield dict(point,kind='business',private=t.get('access')=='private' or not name,name=label,category=category or 'commercial',
               review=not name or not category or k in ('building','landuse','industrial','man_made') or category == 'yes' or t.get('access')=='private')


def read_pbf(path):
    import osmium as osm
    # Resolve only nodes used by selected features, including multipolygon outers.
    path = str(path)
    features, members, ways = {}, {}, {}
    for obj in osm.FileProcessor(path).with_filter(osm.filter.KeyFilter(*KEYS)):
        if obj.is_node():
            yield from classify('n'+str(obj.id),obj.location.lat,obj.location.lon,dict(obj.tags))
            continue
        ref = obj.type_str()+str(obj.id)
        rows = list(classify(ref,-6,147,dict(obj.tags)))
        if not rows:
            continue
        if obj.is_relation() and obj.tags.get('type')=='multipolygon':
            members[ref] = [m.ref for m in obj.members if m.type=='w' and m.role!='inner']
        elif obj.is_way() and 'highway' not in obj.tags:
            members[ref] = [obj.id]
            ways[obj.id] = [n.ref for n in obj.nodes]
        else:
            continue
        features[ref] = rows
    missing = {w for ids in members.values() for w in ids if w not in ways}
    if missing:
        for obj in osm.FileProcessor(path,osm.osm.WAY):
            if obj.id not in missing:
                continue
            ways[obj.id] = [n.ref for n in obj.nodes]
    ids = {n for nodes in ways.values() for n in nodes}
    coords = {n.id:(n.location.lat,n.location.lon) for n in
              osm.FileProcessor(path,osm.osm.NODE) if n.id in ids}
    for ref,rows in features.items():
        pts = [coords[n] for w in members[ref] for n in ways.get(w,[]) if n in coords]
        if not pts:
            continue
        ys,xs = zip(*pts)
        lat,lng = (min(ys)+max(ys))/2,(min(xs)+max(xs))/2
        if 140.8 < lng < 156.1 and -12 < lat < 0:
            for row in rows:
                yield dict(row,lat=round(lat,6),lng=round(lng,6))


def overpass(mode, ref=None):
    if ref:
        if not re.fullmatch(r'[nwr][1-9][0-9]{0,17}',ref):
            raise ValueError('Expected n, w or r and an OSM id')
        query = f'{TYPES[ref[0]]}({ref[1:]});'
    else:
        selectors = ['["amenity"~"(^|;)atm(;|$)",i]', '["atm"]', '["name"~"ATM|cashpoint|cash machine",i]']
        if mode == 'business':
            selectors = ['["shop"]','["craft"]','["office"]','["industrial"]']
            selectors += [f'["{k}"~"^({"|".join(v.split())})(;|$)",i]' for k,v in GROUPS.items()]
            selectors += ['["name"~"limited|ltd|shop|store|supermarket|pharmacy|hardware|hotel|mart|trading|wholesale|bakery|motors|restaurant",i]']
        query = 'area["ISO3166-1"="PG"]["admin_level"="2"]->.png;(' + ''.join(
            'nwr'+s+'(-12,140.8,0,156.1)(area.png);' for s in selectors) + ');'
    # Keep slow public endpoints out of the request path. Bound each attempt.
    params = {'data':'[out:json][timeout:45];'+query+'out tags center;'}
    for url in (MIRROR, API):
        try:
            r = requests.post(url,headers=HEADERS,data=params,timeout=(8,55))
            r.raise_for_status()
            payload = r.json()
            if payload.get('remark') or not payload.get('elements'):
                raise ValueError(str(payload.get('remark') or 'Empty Overpass result')[:180])
            break
        except (requests.RequestException,ValueError):
            print('PNG OSM endpoint unavailable',url,flush=True)
            if url == API:
                raise
    for obj in payload['elements']:
        coord = obj.get('center',obj)
        if 'lat' not in coord:
            continue
        yield from classify(obj['type'][0]+str(obj['id']), coord['lat'],coord['lon'],
                            obj.get('tags',{}),mode,bool(ref))


def download():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'pg.osm.pbf'
        with requests.get(PBF,headers=HEADERS,timeout=(12,90),stream=True) as r:
            r.raise_for_status()
            with path.open('wb') as f:
                for chunk in r.iter_content(262144):
                    if f.tell() > 200_000_000:
                        raise ValueError('Unexpected PNG file size')
                    f.write(chunk)
        print('PNG OSM downloaded',path.stat().st_size,'bytes. Reading features',flush=True)
        return list(read_pbf(path))


def single_object(ref):
    """Read one public OSM feature on demand when both Overpass endpoints fail."""
    if not re.fullmatch(r'[nwr][1-9][0-9]{0,17}',ref):
        raise ValueError('Invalid OSM reference')
    kind, number = TYPES[ref[0]], int(ref[1:])
    suffix = '.json' if kind=='node' else '/full.json'
    url = f'https://api.openstreetmap.org/api/0.6/{kind}/{number}{suffix}'
    with requests.get(url,headers=HEADERS,timeout=(8,25),stream=True) as response:
        response.raise_for_status()
        raw = bytearray()
        for part in response.iter_content(65536):
            raw.extend(part)
            if len(raw)>4000000:
                raise ValueError('Location too large. Use a smaller OSM object')
    import json
    elements = json.loads(raw)['elements']
    target = next(e for e in elements if e['type']==kind and e['id']==number)
    nodes = [e for e in elements if e['type']=='node']
    if not nodes:
        raise ValueError('No coordinates for this feature')
    lat,lng = [(max(n[k] for n in nodes)+min(n[k] for n in nodes))/2 for k in ('lat','lon')]
    return list(classify(ref,lat,lng,target.get('tags',{}),single=True))

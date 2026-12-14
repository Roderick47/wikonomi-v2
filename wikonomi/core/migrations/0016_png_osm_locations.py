"""Import the December PNG snapshot atomically. See PNG_OSM.md."""
import json
import re
from pathlib import Path

from django.db import migrations
from django.utils.text import slugify


def key(name):
    return re.sub('[^a-z0-9]', '', name.lower().replace('&', 'and'))


def seed(apps, schema_editor):
    business = apps.get_model('core', 'Business').objects.using(schema_editor.connection.alias)
    branch = apps.get_model('core', 'BusinessBranch').objects.using(schema_editor.connection.alias)
    # This is a one-time backfill for the populated Wikonomi directory.
    # Leave new installations and empty test databases clean.
    if not business.filter(country_code='PG').exists():
        return
    rows = json.loads((Path(__file__).parent.parent / 'static/core/png_osm_20261210.json').read_text(encoding='utf8'))
    if len(rows) != 2708 or len({r[0] for r in rows}) != len(rows):
        raise ValueError('Invalid PNG snapshot')
    known = {key(b.name): b for b in business.filter(country_code='PG').order_by('-pk')}
    new = []
    for ref, name, lat, lng, category, address in rows:
        if key(name) not in known:
            obj = business.model(
                name=name, country_code='PG',
                slug=f'{slugify(name)[:29]}-pg-osm-{ref}',
                details=category.replace('_', ' ').capitalize() +
                        ' · Unverified listing from © OpenStreetMap contributors (ODbL).',
            )
            known[key(name)] = obj
            new.append(obj)
    business.bulk_create(new, batch_size=400)
    ids = {key(b.name): b.pk for b in business.filter(country_code='PG').order_by('-pk')}
    imported = set(branch.filter(country_code='PG', slug__startswith='pg-osm-')
                   .values_list('slug', flat=True))
    locations = []
    for ref, name, lat, lng, category, address in rows:
        slug = 'pg-osm-' + ref
        if slug in imported:
            continue
        label = address or f'{lat:.4f}, {lng:.4f}'
        locations.append(branch.model(
            canonical_business_id=ids[key(name)], name=label[:255], slug=slug,
            address=address, latitude=lat, longitude=lng, country_code='PG',
            is_active=True, is_main_branch=False,
        ))
    branch.bulk_create(locations, batch_size=400)


class Migration(migrations.Migration):
    dependencies = [('core', '0015_unique_business_name_per_country')]
    operations = [migrations.RunPython(seed)]

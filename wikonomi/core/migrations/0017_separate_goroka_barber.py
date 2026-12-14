from django.db import migrations


def separate(apps, schema_editor):
    # The existing price-backed pin is in Boroko. A name match alone
    # does not establish common ownership with the Goroka location.
    db = schema_editor.connection.alias
    branches = apps.get_model('core', 'BusinessBranch').objects.using(db)
    imported = branches.filter(
        country_code='PG', slug='pg-osm-n12802018426',
        canonical_business__name='Kerapeng Barber',
        canonical_business__country_code='PG',
    ).first()
    prices = apps.get_model('core', 'PriceReport').objects.using(db)
    if imported and prices.filter(
        business_id=imported.canonical_business_id, country_code='PG',
        latitude__range=(-9.56, -9.33), longitude__range=(147.08, 147.31),
    ).exists():
        business = apps.get_model('core', 'Business').objects.using(db).create(
            name='Kerapeng Barber (Goroka)', country_code='PG',
            slug='kerapeng-goroka-pg-osm-n12802018426',
            details='Hairdresser · Unverified listing from © OpenStreetMap contributors (ODbL).',
        )
        branches.filter(pk=imported.pk).update(canonical_business_id=business.pk)


class Migration(migrations.Migration):
    dependencies = [('core', '0016_png_osm_locations')]
    operations = [migrations.RunPython(separate)]

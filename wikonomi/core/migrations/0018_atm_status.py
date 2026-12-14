from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0017_separate_goroka_barber')]
    operations = [
        migrations.CreateModel(
            name='ATMStatus',
            fields=[
                ('osm_id', models.CharField(max_length=32, primary_key=True, serialize=False)),
                ('service', models.CharField(max_length=12)),
                ('cash', models.CharField(max_length=12)),
                ('reported_at', models.DateTimeField(auto_now=True)),
            ],
        ),
    ]

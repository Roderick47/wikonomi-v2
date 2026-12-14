import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0018_atm_status'),
    ]

    operations = [
        migrations.CreateModel(
            name='OSMSync',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('task', models.CharField(choices=[('single', 'Import one OSM object'), ('atm', 'Daily ATMs'), ('business', 'Weekly businesses'), ('full', 'Monthly PNG reconciliation'), ('initial', 'December 2026 backfill')], max_length=16)),
                ('reference', models.CharField(blank=True, help_text='For one object enter n123, w123, r123 or an openstreetmap.org object link.', max_length=120)),
                ('status', models.CharField(default='queued', max_length=16)),
                ('created', models.DateTimeField(auto_now_add=True)),
                ('started', models.DateTimeField(null=True)),
                ('finished', models.DateTimeField(null=True)),
                ('result', models.TextField(blank=True)),
            ],
        ),
        migrations.CreateModel(
            name='OSMPlace',
            fields=[
                ('key', models.CharField(max_length=32, primary_key=True, serialize=False)),
                ('kind', models.CharField(max_length=12)),
                ('name', models.CharField(blank=True, max_length=255)),
                ('published', models.JSONField(blank=True, default=dict)),
                ('proposed', models.JSONField(blank=True, default=dict)),
                ('status', models.CharField(choices=[('live', 'Published'), ('review', 'Needs review'), ('ignored', 'Dismissed')], db_index=True, max_length=16)),
                ('reason', models.CharField(blank=True, max_length=255)),
                ('changed', models.DateTimeField(auto_now=True)),
                ('branch', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='core.businessbranch')),
            ],
        ),
    ]

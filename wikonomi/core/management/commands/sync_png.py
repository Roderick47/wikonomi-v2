"""Single worker. Database leases survive restarts and overlapping deployments."""
import json
import logging
import os
import re
import time

import requests

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import connections, connection, transaction
from django.utils import timezone

from ...models import OSMSync
from ...osm_source import download, overpass, single_object
from ...osm_sync import DATA, reconcile

log = logging.getLogger(__name__)


def parse_ref(value):
    match = re.fullmatch(r'(?:https?://(?:www\.)?openstreetmap\.org/)?(node|way|relation|n|w|r)/?([1-9][0-9]{0,17})(?:[?#].*)?',value.strip())
    if not match:
        raise ValueError('Enter an OpenStreetMap node, way or relation URL or n/w/r and ID')
    return match[1][0]+match[2]


@transaction.atomic
def claim():
    if connection.vendor=='postgresql':
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_xact_lock(737102611)')
    now = timezone.now()
    jobs = OSMSync.objects
    jobs.filter(status='running',started__lt=now-timedelta(minutes=45)).update(
        status='failed',result='Worker interrupted',finished=now)
    if jobs.filter(status='running').exists():
        return
    job = jobs.filter(status='queued').order_by('pk').first()
    if not job:
        for task,days in [('initial',0),('atm',1),('business',7),('full',30)]:
            previous = jobs.filter(task=task).order_by('-pk').first()
            if previous:
                if previous.status=='success' and (not days or previous.finished>now-timedelta(days=days)):
                    continue
                if previous.status=='failed' and previous.finished>now-timedelta(hours=6) and (previous.result.startswith('Sync failed:') or previous.result=='Worker interrupted'):
                    continue
            job = jobs.create(task=task)
            break
    if job:
        job.started,job.status=now,'running'
        job.save()
    return job


def execute(job):
    mode = job.task
    source = {'initial':'snapshot','full':'Geofabrik'}.get(mode,'Overpass')
    try:
        if mode=='initial':
            rows = json.loads((DATA/'png_backfill.json').read_text())['locations']
        elif mode=='full':
            rows = download()
            if sum(p['kind']=='business' for p in rows)<2400 or sum(p['kind']=='atm' for p in rows)<35:
                raise ValueError('PNG extract incomplete. No changes applied')
        elif mode=='single':
            ref = parse_ref(job.reference)
            try:
                rows = list(overpass('all',ref))
            except (requests.RequestException,ValueError):
                source = 'OSM API'
                rows = single_object(ref)
        else:
            try:
                rows = list(overpass(mode))
                if len(rows)<(35 if mode=='atm' else 1800):
                    raise ValueError('Overpass result below safety threshold')
            except (requests.RequestException, ValueError) as exc:
                log.warning('Overpass unavailable for %s: %s',mode,str(exc)[:160])
                recent = OSMSync.objects.filter(task='full',status='success',
                    finished__gt=timezone.now()-timedelta(hours=2)).first()
                if recent:
                    job.status,job.finished='success',timezone.now()
                    job.result = f'Overpass unavailable. Covered by recent Geofabrik reconciliation #{recent.pk}'
                    job.save()
                    return
                source = 'Geofabrik fallback'
                rows = [p for p in download() if p['kind']==mode]
                if len(rows)<(35 if mode=='atm' else 1800):
                    raise ValueError('PNG fallback result below safety threshold')
        if not rows:
            raise ValueError('No matching PNG places')
        with transaction.atomic():
            current = OSMSync.objects.select_for_update().get(pk=job.pk)
            if current.status!='running':
                return
            result = reconcile(rows,mode)
            job.result = json.dumps(dict(result,scanned=len(rows),source=source))
            job.status,job.finished='success',timezone.now()
            job.save()
        print('PNG OSM',mode,job.result,flush=True)
    except Exception as exc:
        OSMSync.objects.filter(pk=job.pk,status='running').update(
            status='failed',finished=timezone.now(),result='Sync failed: '+str(exc)[:480])
        log.exception('PNG OSM job %s failed',job.pk)


class Command(BaseCommand):
    help = 'Run the next due PNG sync or poll continuously with --watch'

    def add_arguments(self,parser):
        parser.add_argument('--watch',action='store_true')

    def handle(self,*args,**options):
        os.environ.setdefault('OSMIUM_POOL_THREADS','2')
        while True:
            job = None
            try:
                job = claim()
                if job:
                    execute(job)
            except Exception:
                if not options['watch']:
                    raise
                log.exception('Could not poll PNG sync')
            finally:
                connections.close_all()
            if not options['watch']:
                break
            time.sleep(10 if job else 60)

from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from .atm_views import SITES
from .models import ATMStatus


class ATMTests(TestCase):
    def test_map_and_reports(self):
        path = '/api/atms/'
        ref = SITES[0]['id']
        payload = {'id': ref, 'service': 'working', 'cash': 'available'}
        rows = self.client.get(path).json()['locations']
        self.assertEqual(len(rows), 48)
        self.assertEqual(len({r for site in rows for r in site['sources']}), 50)
        self.assertEqual(self.client.post(path, payload).status_code, 403)
        user = User.objects.create_user(username='atm-observer')
        self.client.force_login(user)
        key = f'atm-report:{user.pk}:{ref}'
        cache.delete(key)
        self.addCleanup(cache.delete, key)
        for change in [{'id': 'fake'}, {'cash': 'bogus'}, {'service': 'offline'}]:
            self.assertEqual(self.client.post(path, {**payload, **change}).status_code, 400)
        self.assertEqual(self.client.post(path, payload).json()['report']['cash'], 'available')
        self.assertEqual(self.client.post(path, payload).status_code, 429)
        ATMStatus.objects.filter(pk=ref).update(reported_at=timezone.now()-timedelta(hours=2))
        report = self.client.get(path).json()['locations'][0]['report']
        self.assertEqual((report['cash'], report['service']), ('unknown', 'unknown'))
        self.assertTrue(report['reported'])

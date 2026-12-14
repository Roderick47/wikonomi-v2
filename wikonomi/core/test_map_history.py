from datetime import timedelta
from decimal import Decimal
from django.test import TestCase
from django.core.cache import cache
from django.utils import timezone
from django.contrib.auth.models import User
from .models import PriceReport, Product, Business, BusinessBranch


class MapHistoryTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username='map-reader')
        self.product = Product.objects.create(name='Map Rice', slug='map-rice')
        PriceReport.objects.bulk_create([
            PriceReport(product=self.product, user=self.user, price=Decimal('5'),
                        currency='PGK', observed_at=timezone.now(),
                        latitude=-9.44, longitude=147.18)
            for _ in range(503)
        ])
        self.old = PriceReport.objects.order_by('pk').first()
        PriceReport.objects.filter(pk=self.old.pk).update(updated_at=timezone.now()-timedelta(days=60))
        self.old.refresh_from_db()

    def test_all_batches_include_old_prices_without_duplicates(self):
        first = self.client.get('/api/map-prices/').json()
        self.assertEqual(len(first['items']), 500)
        second = self.client.get('/api/map-prices/', {'cursor': first['next_cursor']}).json()
        self.assertIsNone(second['next_cursor'])
        rows = first['items'] + second['items']
        self.assertEqual(len({r['id'] for r in rows}), 503)
        self.assertTrue(next(r for r in rows if r['id'] == self.old.pk)['is_stale'])
        self.assertEqual(sum(r['is_stale'] for r in rows), 1)

    def test_invalid_cursor_and_search(self):
        self.assertEqual(self.client.get('/api/map-prices/', {'cursor': 'bad'}).status_code, 400)
        self.assertEqual(self.client.get('/api/map-prices/', {'q': 'no-such-product'}).json()['items'], [])

    def test_old_report_stays_in_feed_and_reconfirmation_clears_stale(self):
        PriceReport.objects.exclude(pk=self.old.pk).delete()
        response = self.client.get('/')
        # Old observations remain visible without a warning-style badge or grey styling.
        self.assertTrue(self.old.is_stale)
        self.assertContains(response, 'Map Rice')
        self.assertContains(response, 'Reported ')
        self.assertNotContains(response, 'Outdated · Check current price')
        self.assertNotContains(response, 'price-card--stale')
        self.assertNotContains(response, 'wk-map-cluster--stale')
        self.assertContains(response, 'Find, compare and record prices in Papua New Guinea.')
        PriceReport.objects.filter(pk=self.old.pk).update(updated_at=timezone.now())
        self.old.refresh_from_db()
        self.assertFalse(self.old.is_stale)


class BusinessMapTests(TestCase):
    def test_businesses_include_branch_only_and_price_fallback(self):
        store = Business.objects.create(name='Branch shop', slug='branch-shop')
        BusinessBranch.objects.create(canonical_business=store, name='Main', slug='main',
                                      latitude=-9.4, longitude=147.2, is_main_branch=True)
        BusinessBranch.objects.create(canonical_business=store, name='Second', slug='second',
                                      latitude=-9.5, longitude=147.3)
        foreign = Business.objects.create(name='Foreign shop', slug='foreign-shop', country_code='AU')
        BusinessBranch.objects.create(canonical_business=foreign, name='Main', slug='main',
                                      latitude=-33.8, longitude=151.2, country_code='AU')
        fallback = Business.objects.create(name='Price shop', slug='price-shop')
        product = Product.objects.create(name='Business Map Rice', slug='business-map-rice')
        user = User.objects.create_user(username='business-map-reader')
        PriceReport.objects.create(business=fallback, product=product, user=user,
                                   price=Decimal('5'), currency='PGK', observed_at=timezone.now(),
                                   latitude=-9.44, longitude=147.18)
        Business.objects.create(name='Unmapped shop', slug='unmapped-shop')
        response = self.client.get('/api/map-prices/', {'mode': 'businesses'})
        self.assertEqual(response.status_code, 200)
        rows = {row['id']: row for row in response.json()['items']}
        self.assertEqual(set(rows), {store.pk, fallback.pk})
        self.assertEqual(rows[store.pk]['lat'], -9.4)
        self.assertEqual(rows[store.pk]['url'], f'/business/{store.pk}/')
        self.assertEqual(rows[fallback.pk]['lng'], 147.18)
        expanded = self.client.get('/api/map-prices/', {
            'mode': 'businesses', 'branches': 'all',
        }).json()['items']
        self.assertCountEqual(
            [(p['id'], p['lat'], p['lng']) for p in expanded],
            [(store.pk, -9.4, 147.2), (store.pk, -9.5, 147.3), (fallback.pk, -9.44, 147.18)],
        )
        self.assertEqual(self.client.get('/api/map-prices/', {'mode': 'businesses', 'cursor': 'bad'}).status_code, 400)
        self.assertEqual(len(self.client.get('/api/map-prices/').json()['items']), 1)
        self.assertContains(self.client.get('/'), 'id="map-business-filter"')

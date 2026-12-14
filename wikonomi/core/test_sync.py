from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase
from django.utils import timezone

from .atm_views import current_sites
from .models import Business, BusinessBranch, OSMSync, OSMPlace, ATMStatus
from .osm_source import classify, overpass
from .osm_sync import reconcile
from .management.commands.sync_png import parse_ref, claim


class SyncTests(TestCase):
    def setUp(self):
        self.shop = next(classify('n123',-9.45,147.18,{'shop':'hardware','name':'Example Hardware'}))

    def test_protection(self):
        reconcile([self.shop],'business')
        reconcile([self.shop],'business')
        branch = BusinessBranch.objects.get()
        self.assertEqual(Business.objects.count(),1)
        reconcile([dict(self.shop,lat=-9.4501)],'business')
        branch.refresh_from_db()
        self.assertEqual(branch.latitude,-9.4501)
        branch.address='Local correction'
        branch.save()
        reconcile([dict(self.shop,lat=-9.4502)],'business')
        self.assertEqual(OSMPlace.objects.get().status,'review')
        self.assertEqual(BusinessBranch.objects.get().address,'Local correction')
        reconcile([dict(self.shop,ref='w345')],'business')
        self.assertEqual(BusinessBranch.objects.count(),1)
        reconcile([],'full')
        self.assertTrue(BusinessBranch.objects.get().is_active)

    def test_atm(self):
        row = next(classify('n555',-6,148,{'amenity':'atm','operator':'BSP'}))
        reconcile([row],'atm')
        ATMStatus.objects.create(osm_id='n555',cash='empty',service='working')
        reconcile([row,dict(row,ref='w666')],'atm')
        self.assertEqual(current_sites()[0]['bank'],'BSP')
        self.assertEqual(len(current_sites()),1)
        self.assertEqual(ATMStatus.objects.get().cash,'empty')

    def test_schedule(self):
        self.assertEqual(claim().task,'initial')
        self.assertIsNone(claim())
        OSMSync.objects.update(status='success',finished=timezone.now())
        self.assertEqual(claim().task,'atm')
        OSMSync.objects.update(status='success',finished=timezone.now()-timedelta(days=2))
        self.assertEqual(claim().task,'atm')

    @patch(__package__ + '.osm_source.requests.post')
    def test_single(self,post):
        ref = parse_ref('https://www.openstreetmap.org/way/123#map=17')
        self.assertEqual(ref,'w123')
        with self.assertRaises(ValueError):
            parse_ref('https://example.com/node/3')
        post.return_value.json.return_value={'elements':[{'type':'way','id':123,
            'center':{'lat':-6.0,'lon':147.0},'tags':{'name':'New Shop','shop':'yes'}}]}
        reconcile(list(overpass('all',ref)),'single')
        self.assertEqual(OSMPlace.objects.get().status,'review')
        self.assertFalse(Business.objects.exists())

    @patch(__package__ + '.osm_source.requests.post')
    def test_mirror_failure(self,post):
        import requests
        from unittest.mock import Mock
        response = Mock()
        response.json.return_value={'elements':[{'type':'node','id':123,'lat':-6.0,'lon':147.0,
            'tags':{'amenity':'atm','operator':'BSP'}}]}
        post.side_effect=[requests.Timeout(),response]
        rows=list(overpass('atm'))
        self.assertEqual(rows[0]['bank'],'BSP')
        self.assertNotEqual(post.call_args_list[0].args[0],post.call_args_list[1].args[0])

    @patch(__package__ + '.osm_source.requests.get')
    def test_direct_lookup(self,get):
        from .osm_source import single_object
        response = get.return_value.__enter__.return_value
        response.iter_content.return_value=[b'{"elements":[{"type":"node","id":123,"lat":-6,"lon":147,"tags":{"amenity":"atm"}}]}']
        self.assertEqual(single_object('n123')[0]['ref'],'n123')

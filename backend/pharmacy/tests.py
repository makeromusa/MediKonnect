from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APITestCase

from accounts.models import User
from pharmacy.counties import COUNTY_LOCATIONS
from pharmacy.models import InventoryItem


class SeedDataCommandTests(TestCase):
    def test_reuses_existing_admin_without_resetting_its_password(self):
        admin = User.objects.create_user(
            username='existing-admin',
            phone_number='254700000001',
            display_name='Existing administrator',
            role='ADMIN',
            password='keep-this-password',
        )

        call_command('seed_data', stdout=StringIO())
        first_inventory_count = InventoryItem.objects.count()
        call_command('seed_data', stdout=StringIO())

        admin.refresh_from_db()
        self.assertTrue(admin.check_password('keep-this-password'))
        self.assertEqual(User.objects.filter(role='ADMIN').count(), 1)
        self.assertEqual(first_inventory_count, 1845)
        self.assertEqual(InventoryItem.objects.count(), first_inventory_count)


class CountyListTests(APITestCase):
    def test_lists_all_kenyan_counties(self):
        response = self.client.get('/api/medicines/counties/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 47)
        self.assertEqual(len(set(response.data)), 47)
        self.assertEqual(set(response.data), {county for county, _, _, _ in COUNTY_LOCATIONS})

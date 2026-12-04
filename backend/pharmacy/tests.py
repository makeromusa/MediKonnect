from rest_framework.test import APITestCase

from pharmacy.counties import COUNTY_LOCATIONS


class CountyListTests(APITestCase):
    def test_lists_all_kenyan_counties(self):
        response = self.client.get('/api/medicines/counties/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 47)
        self.assertEqual(len(set(response.data)), 47)
        self.assertEqual(set(response.data), {county for county, _, _, _ in COUNTY_LOCATIONS})

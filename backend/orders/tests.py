from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from pharmacy.models import GenericMolecule, InventoryItem, Medicine, Pharmacy


class MediKonnectComplianceAndOrderTests(APITestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            username='254712345678',
            phone_number='254712345678',
            password='password123',
            role='PATIENT',
            display_name='Kevin M.',
        )
        self.pharm_user = User.objects.create_user(
            username='254722334455',
            phone_number='254722334455',
            password='password123',
            role='PHARMACY',
            display_name='Dr. Kamau',
        )
        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            phone_number='254700000001',
            password='password123',
        )
        self.pharmacy = Pharmacy.objects.create(
            owner=self.pharm_user,
            name='Roysambu Care Chemist',
            estate='Roysambu',
            address='TRM Drive',
            latitude='-1.218500',
            longitude='36.889200',
            ppb_premises_no='PPB-PR-88210',
            superintendent_name='Dr. Peter Kamau',
            superintendent_ppb_no='PPB-SUP-1001',
            mpesa_shortcode='174379',
            is_verified=True,
            is_24_hours=True,
            indemnity_signed=True,
        )
        self.unverified_user = User.objects.create_user(
            username='254799887766',
            phone_number='254799887766',
            password='password123',
            role='PHARMACY',
        )
        self.unverified_pharmacy = Pharmacy.objects.create(
            owner=self.unverified_user,
            name='Unverified Chemist',
            estate='Kasarani',
            address='Seasons',
            latitude='-1.225400',
            longitude='36.901200',
            ppb_premises_no='PPB-PR-00000',
            superintendent_name='Test',
            superintendent_ppb_no='PPB-SUP-0000',
            mpesa_shortcode='174379',
            is_verified=False,
            is_24_hours=True,
        )

        paracetamol = GenericMolecule.objects.create(name='Paracetamol')
        morphine = GenericMolecule.objects.create(name='Morphine')
        amox = GenericMolecule.objects.create(name='Amoxicillin')

        self.otc_med = Medicine.objects.create(
            molecule=paracetamol,
            brand_name='Panadol',
            dosage_form='Tablet',
            strength='500mg',
            schedule_class='OTC',
        )
        self.blocked_med = Medicine.objects.create(
            molecule=morphine,
            brand_name='Morphine',
            dosage_form='Tablet',
            strength='10mg',
            schedule_class='CONTROLLED_BLOCKED',
        )
        self.pom_med = Medicine.objects.create(
            molecule=amox,
            brand_name='Amoxil',
            dosage_form='Capsule',
            strength='500mg',
            schedule_class='POM',
        )

        self.otc_inv = InventoryItem.objects.create(
            pharmacy=self.pharmacy,
            medicine=self.otc_med,
            price_kes='120.00',
            available_quantity=20,
            last_verified_at=timezone.now(),
        )
        InventoryItem.objects.create(
            pharmacy=self.pharmacy,
            medicine=self.blocked_med,
            price_kes='500.00',
            available_quantity=5,
            last_verified_at=timezone.now(),
        )
        InventoryItem.objects.create(
            pharmacy=self.unverified_pharmacy,
            medicine=self.otc_med,
            price_kes='90.00',
            available_quantity=10,
            last_verified_at=timezone.now(),
        )
        self.pom_inv = InventoryItem.objects.create(
            pharmacy=self.pharmacy,
            medicine=self.pom_med,
            price_kes='350.00',
            available_quantity=10,
            last_verified_at=timezone.now(),
        )

    def test_pull_only_search_and_ppb_gates(self):
        res_short = self.client.get('/api/medicines/search/?q=Pa')
        self.assertEqual(res_short.status_code, 200)
        self.assertEqual(res_short.json()['results'], [])

        res_blocked = self.client.get('/api/medicines/search/?q=Morphine')
        self.assertEqual(res_blocked.status_code, 200)
        self.assertEqual(res_blocked.json()['results'], [])

        res_ok = self.client.get('/api/medicines/search/?q=Para&lat=-1.2185&lng=36.8892')
        self.assertEqual(res_ok.status_code, 200)
        results = res_ok.json()['results']
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['pharmacy']['name'], 'Roysambu Care Chemist')
        self.assertEqual(results[0]['distance_km'], 0.0)

    def test_otc_reservation_pack_limit_and_full_dispense_flow(self):
        self.client.force_authenticate(user=self.patient)

        # Max 5 packs per item
        over_cap = self.client.post('/api/reservations/', {
            'pharmacy_id': self.pharmacy.id,
            'items': [{'inventory_item_id': self.otc_inv.id, 'quantity': 6}],
        }, format='json')
        self.assertEqual(over_cap.status_code, 400)

        # Valid reservation
        res = self.client.post('/api/reservations/', {
            'pharmacy_id': self.pharmacy.id,
            'items': [{'inventory_item_id': self.otc_inv.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(res.status_code, 201)
        res_id = res.json()['id']
        self.assertEqual(res.json()['status'], 'PENDING_PAYMENT')

        # Callback confirms and generates 4-digit PIN
        from payments.models import PaymentTransaction
        tx = PaymentTransaction.objects.create(
            reservation_id=res_id,
            channel='STK_PUSH',
            checkout_request_id='ws_CO_TEST_12345',
            phone_number='254712345678',
            amount_kes='240.00',
            status='PENDING',
        )
        cb = self.client.post('/api/payments/mpesa/callback/', {
            'checkout_request_id': tx.checkout_request_id,
            'result_code': 0,
        }, format='json')
        self.assertEqual(cb.status_code, 200)

        order = self.client.get(f'/api/reservations/{res_id}/').json()
        self.assertEqual(order['status'], 'CONFIRMED')
        pin = order['pickup_pin_display']
        self.assertEqual(len(pin), 4)

        # Pharmacy dispenses with PIN
        self.client.force_authenticate(user=self.pharm_user)
        disp = self.client.post(f'/api/reservations/{res_id}/dispense/', {
            'pickup_pin': pin,
            'paper_rx_sighted': True,
            'etims_receipt_no': 'ETIMS-TEST-01',
        }, format='json')
        self.assertEqual(disp.status_code, 200)
        self.assertEqual(disp.json()['status'], 'DISPENSED')

    @patch('payments.views.MpesaClient.stk_push', side_effect=RuntimeError('provider unavailable'))
    def test_stk_push_failure_does_not_create_fake_transaction(self, _stk_push):
        self.client.force_authenticate(user=self.patient)
        reservation = self.client.post('/api/reservations/', {
            'pharmacy_id': self.pharmacy.id,
            'items': [{'inventory_item_id': self.otc_inv.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(reservation.status_code, 201)

        response = self.client.post('/api/payments/stk-push/', {
            'reservation_id': reservation.json()['id'],
        }, format='json')

        self.assertEqual(response.status_code, 502)
        self.assertIn('Could not start M-Pesa payment', response.json()['detail'])
        from payments.models import PaymentTransaction
        self.assertFalse(PaymentTransaction.objects.exists())

    @patch('payments.views.MpesaClient.stk_push')
    def test_stk_push_rejection_does_not_create_transaction(self, stk_push):
        self.client.force_authenticate(user=self.patient)
        reservation = self.client.post('/api/reservations/', {
            'pharmacy_id': self.pharmacy.id,
            'items': [{'inventory_item_id': self.otc_inv.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(reservation.status_code, 201)
        stk_push.return_value.json.return_value = {
            'ResponseCode': '1',
            'CheckoutRequestID': 'rejected-checkout',
        }

        response = self.client.post('/api/payments/stk-push/', {
            'reservation_id': reservation.json()['id'],
        }, format='json')

        self.assertEqual(response.status_code, 502)
        from payments.models import PaymentTransaction
        self.assertFalse(PaymentTransaction.objects.exists())

    def test_pom_rx_gate_and_admin_blocked_from_rx_url(self):
        self.client.force_authenticate(user=self.patient)
        img = SimpleUploadedFile('rx.jpg', b'fake-jpeg-bytes', content_type='image/jpeg')
        res = self.client.post('/api/reservations/', {
            'pharmacy_id': self.pharmacy.id,
            'items': f'[{{"inventory_item_id": {self.pom_inv.id}, "quantity": 1}}]',
            'prescription_image': img,
            'dpa_consent': 'true',
        })
        self.assertEqual(res.status_code, 201)
        res_id = res.json()['id']
        self.assertEqual(res.json()['status'], 'PENDING_RX')

        # Admin strictly blocked from Rx image URL (ODPC DPA 2019)
        self.client.force_authenticate(user=self.admin_user)
        blocked = self.client.get(f'/api/reservations/{res_id}/rx-url/')
        self.assertEqual(blocked.status_code, 403)

    def test_real_pharmacist_onboarding_human_verification_add_medicine_and_business_rules(self):
        # 1. Register a real pharmacist account (starts unverified)
        reg = self.client.post('/api/auth/register/', {
            'phone_number': '0733445566',
            'password': 'StrongPass@2026',
            'display_name': 'Dr. Achieng',
            'role': 'PHARMACY',
            'pharmacy_name': 'Westlands MedCare',
            'estate': 'Westlands',
            'ppb_premises_no': 'PPB-PR-77889',
            'superintendent_name': 'Dr. Achieng',
            'superintendent_ppb_no': 'PPB-SUP-7788',
            'mpesa_shortcode': '600123',
            'shortcode_type': 'PAYBILL',
            'indemnity_signed': True,
        }, format='json')
        self.assertEqual(reg.status_code, 201)
        pharm_token = reg.json()['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {pharm_token}')

        # 2. Unverified pharmacist is blocked from adding inventory (PPB Gate)
        blocked_add = self.client.post('/api/pharmacy/inventory/', {
            'medicine': self.otc_med.id,
            'price_kes': '100.00',
            'available_quantity': 10,
        }, format='json')
        self.assertEqual(blocked_add.status_code, 403)

        # 3. Human-in-the-loop Admin verifies the pharmacy
        from pharmacy.models import PPBAuditLog, Pharmacy
        new_pharm = Pharmacy.objects.get(ppb_premises_no='PPB-PR-77889')
        new_pharm.is_verified = True
        new_pharm.verified_at = timezone.now()
        new_pharm.save(update_fields=['is_verified', 'verified_at'])
        PPBAuditLog.objects.create(
            pharmacy=new_pharm,
            admin=self.admin_user,
            ppb_qr_checked=True,
            paybill_matched=True,
            gps_matched=True,
            indemnity_signed=True,
            action='APPROVED',
        )

        # 4. Verified pharmacist adds OTC catalog item
        ok_add = self.client.post('/api/pharmacy/inventory/', {
            'medicine': self.otc_med.id,
            'price_kes': '105.00',
            'available_quantity': 15,
        }, format='json')
        self.assertEqual(ok_add.status_code, 201)

        # 5. Business rule: Azithromycin requested as OTC is forced to POM
        pom_add = self.client.post('/api/pharmacy/inventory/', {
            'molecule_name': 'Azithromycin',
            'brand_name': 'Zithromax',
            'dosage_form': 'Tablet',
            'strength': '500mg',
            'schedule_class': 'OTC',
            'price_kes': '450.00',
            'available_quantity': 10,
        }, format='json')
        self.assertEqual(pom_add.status_code, 201)
        self.assertEqual(pom_add.json()['medicine_detail']['schedule_class'], 'POM')
        self.assertTrue(pom_add.json()['medicine_detail']['requires_prescription'])

        # 6. Business rule: Controlled narcotics blocked
        narcotic_add = self.client.post('/api/pharmacy/inventory/', {
            'molecule_name': 'Tramadol',
            'brand_name': 'Tramal',
            'schedule_class': 'OTC',
            'price_kes': '500.00',
            'available_quantity': 5,
        }, format='json')
        self.assertEqual(narcotic_add.status_code, 400)

    def test_password_suggestions_and_reset(self):
        self.client.credentials()
        sug = self.client.get('/api/auth/password-suggestions/')
        self.assertEqual(sug.status_code, 200)
        self.assertEqual(len(sug.json()['suggestions']), 3)
        new_pw = sug.json()['suggestions'][0]

        reset = self.client.post('/api/auth/password-reset/', {
            'phone_number': '0712345678',
            'display_name': 'Kevin M.',
            'new_password': new_pw,
        }, format='json')
        self.assertEqual(reset.status_code, 200)

        login_07 = self.client.post('/api/auth/login/', {
            'username': '0712345678',
            'password': new_pw,
        }, format='json')
        self.assertEqual(login_07.status_code, 200)

        login_254 = self.client.post('/api/auth/login/', {
            'username': '254712345678',
            'password': new_pw,
        }, format='json')
        self.assertEqual(login_254.status_code, 200)

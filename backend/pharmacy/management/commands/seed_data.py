from datetime import date, time, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import User
from pharmacy.models import GenericMolecule, InventoryItem, Medicine, PPBAuditLog, Pharmacy


class Command(BaseCommand):
    help = 'Seed MediKonnect with Kenyan PPB-verified pharmacies (GPS coords), molecules, and medicines.'

    def handle(self, *args, **options):
        admin, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'display_name': 'Asman Musa (PPB Admin)',
                'role': 'ADMIN',
                'phone_number': '254700000001',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        admin.set_password('admin123')
        admin.save()

        patient, _ = User.objects.get_or_create(
            username='254712345678',
            defaults={
                'display_name': 'Kevin (Roysambu)',
                'role': 'PATIENT',
                'phone_number': '254712345678',
            },
        )
        patient.set_password('patient123')
        patient.save()

        pharmacies_spec = [
            {
                'username': '254722334455',
                'display_name': 'Dr. Peter Kamau',
                'name': 'Roysambu Care Chemist',
                'estate': 'Roysambu',
                'ward': 'Roysambu Ward',
                'address': 'TRM Drive, Opp. Quickmart, Roysambu',
                'lat': '-1.218500',
                'lng': '36.889200',
                'premises': 'PPB-PR-88210',
                'sup_name': 'Dr. Peter Kamau',
                'sup_ppb': 'PPB-R-10421',
                'shortcode': '522522',
                'stype': 'PAYBILL',
                'verified': True,
                'is_24h': True,
            },
            {
                'username': '254733445566',
                'display_name': 'Dr. Grace Achieng',
                'name': 'Neema Seasons Pharmacy',
                'estate': 'Kasarani',
                'ward': 'Kasarani Seasons',
                'address': 'Seasons Road, Kasarani',
                'lat': '-1.225400',
                'lng': '36.901200',
                'premises': 'PPB-PR-90112',
                'sup_name': 'Dr. Grace Achieng',
                'sup_ppb': 'PPB-R-11890',
                'shortcode': '819201',
                'stype': 'TILL',
                'verified': True,
                'is_24h': True,
            },
            {
                'username': '254744556677',
                'display_name': 'Dr. Mwangi Njoroge',
                'name': 'Kiambu Town HealthMart',
                'estate': 'Kiambu',
                'ward': 'Kiambu Township',
                'address': 'Biashara Street, Kiambu',
                'lat': '-1.171400',
                'lng': '36.835600',
                'premises': 'PPB-PR-77301',
                'sup_name': 'Dr. Mwangi Njoroge',
                'sup_ppb': 'PPB-R-09214',
                'shortcode': '400200',
                'stype': 'PAYBILL',
                'verified': True,
                'is_24h': True,
            },
            {
                'username': '254755667788',
                'display_name': 'Dr. Ali Hassan',
                'name': 'Westlands Wellness Pharmacy',
                'estate': 'Westlands',
                'ward': 'Parklands/Highridge',
                'address': 'Woodvale Grove, Westlands',
                'lat': '-1.264700',
                'lng': '36.802500',
                'premises': 'PPB-PR-99401',
                'sup_name': 'Dr. Ali Hassan',
                'sup_ppb': 'PPB-R-12999',
                'shortcode': '711800',
                'stype': 'PAYBILL',
                'verified': False,
                'is_24h': False,
            },
        ]

        pharm_objs = []
        for s in pharmacies_spec:
            u, _ = User.objects.get_or_create(
                username=s['username'],
                defaults={'display_name': s['display_name'], 'role': 'PHARMACY', 'phone_number': s['username']},
            )
            u.set_password('pharmacy123')
            u.save()

            ph, _ = Pharmacy.objects.get_or_create(
                owner=u,
                defaults={
                    'name': s['name'],
                    'estate': s['estate'],
                    'ward': s['ward'],
                    'address': s['address'],
                    'phone_number': s['username'],
                    'latitude': Decimal(s['lat']),
                    'longitude': Decimal(s['lng']),
                    'ppb_premises_no': s['premises'],
                    'superintendent_name': s['sup_name'],
                    'superintendent_ppb_no': s['sup_ppb'],
                    'ppb_expiry_date': date(2026, 12, 31),
                    'indemnity_signed': True,
                    'is_verified': s['verified'],
                    'verified_at': timezone.now() if s['verified'] else None,
                    'mpesa_shortcode': s['shortcode'],
                    'shortcode_type': s['stype'],
                    'mpesa_account_name': s['name'],
                    'opens_at': time(8, 0),
                    'closes_at': time(22, 0),
                    'is_24_hours': s['is_24h'],
                },
            )
            if s['verified'] and not ph.ppb_audit_logs.exists():
                PPBAuditLog.objects.create(
                    pharmacy=ph,
                    admin=admin,
                    ppb_qr_checked=True,
                    paybill_matched=True,
                    gps_matched=True,
                    indemnity_signed=True,
                    action='APPROVED',
                    notes='Initial seeded PPB verification',
                )
            pharm_objs.append(ph)

        meds_spec = [
            ('Paracetamol', 'Panadol', 'Tablet', '500mg (10s)', 'OTC'),
            ('Amoxicillin', 'Amoxil', 'Capsule', '500mg (15s)', 'POM'),
            ('Metformin', 'Glucophage', 'Tablet', '500mg (30s)', 'POM'),
            ('Amlodipine', 'Norvasc', 'Tablet', '5mg (30s)', 'POM'),
            ('Salbutamol', 'Ventolin', 'Inhaler', '100mcg', 'POM'),
            ('Cetirizine', 'Zyrtec', 'Tablet', '10mg (10s)', 'OTC'),
            ('Ibuprofen', 'Brufen', 'Tablet', '400mg (10s)', 'OTC'),
            ('Morphine', 'Morphine Sulfate', 'Solution', '10mg/5ml', 'CONTROLLED_BLOCKED'),
        ]
        med_objs = {}
        for mol_name, brand, form, strength, sched in meds_spec:
            mol, _ = GenericMolecule.objects.get_or_create(name=mol_name)
            m, _ = Medicine.objects.get_or_create(
                molecule=mol,
                strength=strength,
                defaults={'brand_name': brand, 'dosage_form': form, 'schedule_class': sched},
            )
            med_objs[mol_name] = m

        now = timezone.now()
        listings = [
            (pharm_objs[0], 'Paracetamol', '120.00', 45, now - timedelta(minutes=18)),
            (pharm_objs[1], 'Paracetamol', '160.00', 30, now - timedelta(hours=3)),
            (pharm_objs[2], 'Paracetamol', '110.00', 22, now - timedelta(minutes=45)),
            (pharm_objs[0], 'Amoxicillin', '350.00', 18, now - timedelta(minutes=12)),
            (pharm_objs[1], 'Amoxicillin', '480.00', 2, now - timedelta(hours=1)),
            (pharm_objs[0], 'Metformin', '420.00', 25, now - timedelta(minutes=25)),
            (pharm_objs[2], 'Metformin', '380.00', 15, now - timedelta(hours=7)),
            (pharm_objs[0], 'Amlodipine', '390.00', 20, now - timedelta(minutes=10)),
            (pharm_objs[1], 'Salbutamol', '650.00', 10, now - timedelta(minutes=40)),
            (pharm_objs[0], 'Salbutamol', '580.00', 2, now - timedelta(minutes=5)),
            (pharm_objs[0], 'Cetirizine', '150.00', 40, now - timedelta(minutes=15)),
            (pharm_objs[1], 'Ibuprofen', '180.00', 22, now - timedelta(hours=2)),
        ]
        for ph, mol_name, price, qty, verified_at in listings:
            InventoryItem.objects.get_or_create(
                pharmacy=ph,
                medicine=med_objs[mol_name],
                defaults={
                    'price_kes': Decimal(price),
                    'available_quantity': qty,
                    'is_available': qty > 0,
                    'last_verified_at': verified_at,
                },
            )

        self.stdout.write(self.style.SUCCESS('Seeded MediKonnect Kenyan geo-data successfully.'))

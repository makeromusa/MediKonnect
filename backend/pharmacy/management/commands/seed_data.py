from datetime import date, time, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from accounts.models import User
from pharmacy.counties import COUNTY_LOCATIONS
from pharmacy.models import GenericMolecule, InventoryItem, Medicine, PPBAuditLog, Pharmacy


class Command(BaseCommand):
    help = 'Seed nationwide pharmacy locations, molecules, and medicines.'

    def handle(self, *args, **options):
        admin = User.objects.filter(role='ADMIN').order_by('pk').first()
        if admin is None:
            admin = User.objects.filter(username='admin').first()
        if admin is None:
            if User.objects.filter(phone_number='254700000001').exists():
                raise CommandError(
                    'The seed admin phone number is already assigned to a non-admin user.'
                )
            admin = User.objects.create_user(
                username='admin',
                display_name='Asman Musa (PPB Admin)',
                role='ADMIN',
                phone_number='254700000001',
                password='admin123',
                is_staff=True,
                is_superuser=True,
            )
        elif admin.role != 'ADMIN':
            raise CommandError(
                'The existing "admin" account is not an administrator; refusing to change its role.'
            )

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
        pharmacies_spec.extend(
            {
                'username': f'demo-ph-{index:02d}',
                'phone': f'DEMO-KE-{index:03d}',
                'display_name': f'Pharmacy Operator {index:02d}',
                'name': f'{county} Community Pharmacy',
                'estate': county,
                'ward': headquarters,
                'address': f'{headquarters}, {county}',
                'lat': f'{latitude:.6f}',
                'lng': f'{longitude:.6f}',
                'premises': f'PPB-PR-{90000 + index}',
                'sup_name': 'Pharmacy Superintendent',
                'sup_ppb': f'PPB-R-{19000 + index}',
                'shortcode': '174379',
                'stype': 'PAYBILL',
                'verified': True,
                'is_24h': False,
                'demo_only': True,
            }
            for index, (county, headquarters, latitude, longitude) in enumerate(COUNTY_LOCATIONS, 1)
        )

        pharm_objs = []
        for s in pharmacies_spec:
            u, _ = User.objects.get_or_create(
                username=s['username'],
                defaults={
                    'display_name': s['display_name'],
                    'role': 'PHARMACY',
                    'phone_number': s.get('phone', s['username']),
                },
            )
            u.display_name = s['display_name']
            u.phone_number = s.get('phone', s['username'])
            u.set_password('pharmacy123')
            u.save()

            pharmacy_defaults = {
                'name': s['name'],
                'estate': s['estate'],
                'ward': s['ward'],
                'address': s['address'],
                'phone_number': s.get('phone', s['username']),
                'latitude': Decimal(s['lat']),
                'longitude': Decimal(s['lng']),
                'ppb_premises_no': s['premises'],
                'superintendent_name': s['sup_name'],
                'superintendent_ppb_no': s['sup_ppb'],
                'ppb_expiry_date': date(2026, 12, 31),
                'indemnity_signed': True,
                'is_verified': s['verified'],
                'verified_at': timezone.now() if s['verified'] and not s.get('demo_only') else None,
                'mpesa_shortcode': s['shortcode'],
                'shortcode_type': s['stype'],
                'mpesa_account_name': s['name'],
                'opens_at': time(8, 0),
                'closes_at': time(22, 0),
                'is_24_hours': s['is_24h'],
            }
            ph, _ = Pharmacy.objects.get_or_create(
                owner=u,
                defaults=pharmacy_defaults,
            )
            if s.get('demo_only'):
                for field, value in pharmacy_defaults.items():
                    setattr(ph, field, value)
                ph.save(update_fields=list(pharmacy_defaults))
            if s['verified'] and not s.get('demo_only') and not ph.ppb_audit_logs.exists():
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
            ('Aspirin', 'Generic', 'Tablet', '300mg', 'OTC'),
            ('Loratadine', 'Generic', 'Tablet', '10mg', 'OTC'),
            ('Chlorpheniramine', 'Generic', 'Tablet', '4mg', 'OTC'),
            ('Omeprazole', 'Generic', 'Capsule', '20mg', 'POM'),
            ('Loperamide', 'Generic', 'Capsule', '2mg', 'OTC'),
            ('Oral Rehydration Salts', 'Generic', 'Sachet', 'Standard', 'OTC'),
            ('Zinc Sulfate', 'Generic', 'Tablet', '20mg', 'OTC'),
            ('Guaifenesin', 'Generic', 'Syrup', '100mg/5ml', 'OTC'),
            ('Clotrimazole', 'Generic', 'Cream', '1%', 'OTC'),
            ('Miconazole', 'Generic', 'Cream', '2%', 'OTC'),
            ('Diclofenac', 'Generic', 'Tablet', '50mg', 'POM'),
            ('Naproxen', 'Generic', 'Tablet', '250mg', 'POM'),
            ('Losartan', 'Generic', 'Tablet', '50mg', 'POM'),
            ('Enalapril', 'Generic', 'Tablet', '10mg', 'POM'),
            ('Hydrochlorothiazide', 'Generic', 'Tablet', '25mg', 'POM'),
            ('Atorvastatin', 'Generic', 'Tablet', '20mg', 'POM'),
            ('Simvastatin', 'Generic', 'Tablet', '20mg', 'POM'),
            ('Gliclazide', 'Generic', 'Tablet', '80mg', 'POM'),
            ('Glimepiride', 'Generic', 'Tablet', '2mg', 'POM'),
            ('Levothyroxine', 'Generic', 'Tablet', '50mcg', 'POM'),
            ('Azithromycin', 'Generic', 'Tablet', '500mg', 'POM'),
            ('Doxycycline', 'Generic', 'Capsule', '100mg', 'POM'),
            ('Ciprofloxacin', 'Generic', 'Tablet', '500mg', 'POM'),
            ('Metronidazole', 'Generic', 'Tablet', '400mg', 'POM'),
            ('Fluconazole', 'Generic', 'Capsule', '150mg', 'POM'),
            ('Acyclovir', 'Generic', 'Tablet', '400mg', 'POM'),
            ('Prednisolone', 'Generic', 'Tablet', '5mg', 'POM'),
            ('Montelukast', 'Generic', 'Tablet', '10mg', 'POM'),
            ('Budesonide', 'Generic', 'Inhaler', '200mcg', 'POM'),
            ('Human Insulin Regular', 'Generic', 'Injection', '100IU/ml', 'POM'),
            ('Ferrous Sulfate', 'Generic', 'Tablet', '200mg', 'OTC'),
            ('Folic Acid', 'Generic', 'Tablet', '5mg', 'OTC'),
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
        inventory_rows = [
            InventoryItem(
                pharmacy=ph,
                medicine=med_objs[mol_name],
                price_kes=Decimal(price),
                available_quantity=qty,
                is_available=qty > 0,
                last_verified_at=verified_at,
            )
            for ph, mol_name, price, qty, verified_at in listings
        ]

        for county_index, ph in enumerate(pharm_objs[4:], 1):
            for medicine_index, medicine in enumerate(med_objs.values(), 1):
                if medicine.schedule_class == 'CONTROLLED_BLOCKED':
                    continue
                inventory_rows.append(
                    InventoryItem(
                        pharmacy=ph,
                        medicine=medicine,
                        price_kes=Decimal(100 + (county_index * 7 + medicine_index * 23) % 800),
                        available_quantity=5 + (county_index + medicine_index) % 30,
                        is_available=True,
                        last_verified_at=now,
                    )
                )

        existing_pairs = set(
            InventoryItem.objects.filter(
                pharmacy_id__in=[ph.pk for ph in pharm_objs],
                medicine_id__in=[medicine.pk for medicine in med_objs.values()],
            ).values_list('pharmacy_id', 'medicine_id')
        )
        new_inventory = []
        for item in inventory_rows:
            pair = (item.pharmacy_id, item.medicine_id)
            if pair not in existing_pairs:
                new_inventory.append(item)
                existing_pairs.add(pair)

        self.stdout.write(f'Adding {len(new_inventory)} inventory listings...')
        InventoryItem.objects.bulk_create(
            new_inventory,
            batch_size=500,
            ignore_conflicts=True,
        )

        self.stdout.write(self.style.SUCCESS(
            f'Seeded {len(COUNTY_LOCATIONS)} counties and {len(med_objs)} medicines.'
        ))

from datetime import time
from django.conf import settings
from django.db import models
from django.utils import timezone


class Pharmacy(models.Model):
    SHORTCODE_CHOICES = (
        ('PAYBILL', 'M-Pesa Paybill'),
        ('TILL', 'M-Pesa Buy Goods Till'),
    )

    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pharmacy')
    name = models.CharField(max_length=150)
    estate = models.CharField(max_length=100, db_index=True)
    ward = models.CharField(max_length=100, blank=True)
    address = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=15)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, default=-1.221900)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, default=36.889500)

    # PPB Cap 244 Licensing
    ppb_premises_no = models.CharField(max_length=50, unique=True)
    superintendent_name = models.CharField(max_length=150, blank=True)
    superintendent_ppb_no = models.CharField(max_length=50, blank=True)
    ppb_expiry_date = models.DateField(null=True, blank=True)
    indemnity_signed = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False, db_index=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    # Zero-Escrow Direct M-Pesa Shortcode
    mpesa_shortcode = models.CharField(max_length=20, default='174379')
    shortcode_type = models.CharField(max_length=10, choices=SHORTCODE_CHOICES, default='PAYBILL')
    mpesa_account_name = models.CharField(max_length=150, blank=True)

    # Operating Hours
    opens_at = models.TimeField(default=time(8, 0))
    closes_at = models.TimeField(default=time(21, 0))
    is_24_hours = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Pharmacies'
        indexes = [models.Index(fields=['estate', 'is_verified'])]

    def is_open_now(self) -> bool:
        if self.is_24_hours:
            return True
        now_t = timezone.localtime(timezone.now()).time()
        if self.opens_at <= self.closes_at:
            return self.opens_at <= now_t <= self.closes_at
        return now_t >= self.opens_at or now_t <= self.closes_at

    class Meta:
        verbose_name = 'Verified Pharmacy'
        verbose_name_plural = 'Verified Pharmacies'

    def __str__(self):
        return f"{self.name} ({self.estate})"


class PendingPharmacy(Pharmacy):
    class Meta:
        proxy = True
        verbose_name = 'Pharmacy Verification Request'
        verbose_name_plural = 'Pharmacy Verification Requests'


CONTROLLED_MOLECULES = {
    'morphine', 'codeine', 'tramadol', 'pethidine', 'fentanyl',
    'oxycodone', 'diazepam', 'alprazolam', 'lorazepam', 'clonazepam', 'methadone',
}

POM_MOLECULES = {
    'amoxicillin', 'azithromycin', 'ciprofloxacin', 'metronidazole', 'cefuroxime',
    'ceftriaxone', 'doxycycline', 'metformin', 'glibenclamide', 'insulin',
    'losartan', 'amlodipine', 'atenolol', 'enalapril', 'atorvastatin',
    'omeprazole', 'salbutamol', 'prednisolone', 'artemether', 'lumefantrine',
    'fluconazole', 'acyclovir',
}


def classify_schedule_class(molecule_name: str, requested_class: str = 'OTC') -> str:
    """Enforce PPB Cap 244 / 245 schedule rules: controlled narcotics blocked, Rx molecules forced to POM."""
    key = (molecule_name or '').strip().lower()
    if any(c in key for c in CONTROLLED_MOLECULES):
        return 'CONTROLLED_BLOCKED'
    if any(p in key for p in POM_MOLECULES):
        return 'POM'
    return 'POM' if requested_class == 'POM' else 'OTC'


class GenericMolecule(models.Model):
    name = models.CharField(max_length=150, unique=True, db_index=True)

    def __str__(self):
        return self.name


class Medicine(models.Model):
    SCHEDULE_CHOICES = (
        ('OTC', 'Over-The-Counter (OTC)'),
        ('POM', 'Prescription-Only Medicine (POM)'),
        ('CONTROLLED_BLOCKED', 'Controlled Narcotic/Psychotropic (Blocked)'),
    )

    molecule = models.ForeignKey(GenericMolecule, on_delete=models.PROTECT, related_name='medicines')
    brand_name = models.CharField(max_length=150, blank=True, db_index=True)
    dosage_form = models.CharField(max_length=50, default='Tablet')
    strength = models.CharField(max_length=50, blank=True)
    schedule_class = models.CharField(max_length=25, choices=SCHEDULE_CHOICES, default='OTC', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def requires_prescription(self) -> bool:
        return self.schedule_class == 'POM'

    def __str__(self):
        brand = f" ({self.brand_name})" if self.brand_name else ""
        return f"{self.molecule.name}{brand} {self.strength}".strip()


class InventoryItem(models.Model):
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='inventory')
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name='listings')
    price_kes = models.DecimalField(max_digits=10, decimal_places=2)
    available_quantity = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    last_verified_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('pharmacy', 'medicine')
        indexes = [models.Index(fields=['medicine', 'price_kes'])]

    def __str__(self):
        return f"{self.medicine} @ {self.pharmacy.name} - KES {self.price_kes}"


class PPBAuditLog(models.Model):
    ACTION_CHOICES = (
        ('APPROVED', 'Approved PPB License'),
        ('SUSPENDED', 'Suspended Pharmacy'),
        ('REJECTED', 'Rejected Application'),
    )
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='ppb_audit_logs')
    admin = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    ppb_qr_checked = models.BooleanField(default=False)
    paybill_matched = models.BooleanField(default=False)
    gps_matched = models.BooleanField(default=False)
    indemnity_signed = models.BooleanField(default=False)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pharmacy.name} - {self.get_action_display()}"


class Review(models.Model):
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='reviews')
    reservation = models.OneToOneField('orders.Reservation', on_delete=models.CASCADE, related_name='review')
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pharmacy.name} ({self.rating}/5)"

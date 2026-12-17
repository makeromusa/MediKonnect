import hashlib
import uuid
from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db import models, transaction
from django.utils import timezone
from pharmacy.models import InventoryItem, Pharmacy


def generate_reference_code() -> str:
    return f"MK-{uuid.uuid4().hex[:6].upper()}"


class Reservation(models.Model):
    ORDER_TYPE_CHOICES = (
        ('OTC', 'OTC Only'),
        ('POM', 'Prescription Only'),
        ('MIXED', 'Mixed Cart'),
    )
    STATUS_CHOICES = (
        ('PENDING_RX', 'Pending Rx Verification'),
        ('PENDING_PAYMENT', 'Pending Payment (12-Min Lock)'),
        ('MANUAL_REVIEW', 'Manual M-Pesa TransID Review'),
        ('CONFIRMED', 'Confirmed (Pickup PIN Issued)'),
        ('DISPENSED', 'Dispensed'),
        ('EXPIRED', 'Expired'),
        ('CANCELLED', 'Cancelled'),
    )

    reference_code = models.CharField(max_length=12, unique=True, default=generate_reference_code)
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reservations')
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='reservations')
    order_type = models.CharField(max_length=10, choices=ORDER_TYPE_CHOICES, default='OTC')
    total_amount_kes = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='PENDING_PAYMENT', db_index=True)
    pickup_pin_hash = models.CharField(max_length=128, blank=True, null=True)
    pickup_pin_display = models.CharField(max_length=8, blank=True, null=True)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    dpa_consent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def set_pickup_pin(self, raw_pin: str):
        self.pickup_pin_hash = make_password(raw_pin)
        self.pickup_pin_display = raw_pin

    def check_pickup_pin(self, raw_pin: str) -> bool:
        return bool(self.pickup_pin_hash and check_password(raw_pin, self.pickup_pin_hash))

    def __str__(self):
        return f"{self.reference_code} ({self.status})"


class ReservationItem(models.Model):
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='items')
    inventory_item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name='reservation_items')
    quantity = models.PositiveIntegerField()
    unit_price_kes = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal_kes = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.inventory_item.medicine} x{self.quantity}"


class PrescriptionRecord(models.Model):
    FILL_STATUS_CHOICES = (
        ('UNFILLED', 'Unfilled'),
        ('PARTIAL', 'Partial Fill'),
        ('FULL', 'Fully Dispensed'),
    )
    reservation = models.OneToOneField(Reservation, on_delete=models.CASCADE, related_name='prescription')
    rx_image = models.ImageField(upload_to='prescriptions/', null=True, blank=True)
    rx_storage_path = models.CharField(max_length=255, blank=True)
    rx_sha256 = models.CharField(max_length=64, db_index=True, blank=True)
    fill_status = models.CharField(max_length=15, choices=FILL_STATUS_CHOICES, default='UNFILLED')
    rejection_reason = models.TextField(blank=True)
    paper_rx_sighted = models.BooleanField(default=False)
    etims_receipt_no = models.CharField(max_length=64, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rx {self.reservation.reference_code} ({self.get_fill_status_display()})"

    def save(self, *args, **kwargs):
        if self.rx_image and not self.rx_sha256:
            hasher = hashlib.sha256()
            for chunk in self.rx_image.chunks():
                hasher.update(chunk)
            self.rx_sha256 = hasher.hexdigest()
        super().save(*args, **kwargs)


def release_reservation_stock(reservation):
    """Return all reserved quantities for a reservation back to available stock."""
    for item in reservation.items.select_related('inventory_item').all():
        inv = InventoryItem.objects.select_for_update().get(pk=item.inventory_item_id)
        release_qty = min(inv.reserved_quantity, item.quantity)
        inv.reserved_quantity -= release_qty
        inv.available_quantity += release_qty
        inv.save(update_fields=['reserved_quantity', 'available_quantity', 'updated_at'])


def release_expired_holds():
    """Self-healing sweep: returns expired PENDING_PAYMENT holds back to available_quantity."""
    now = timezone.now()
    expired_qs = Reservation.objects.filter(status='PENDING_PAYMENT', expires_at__isnull=False, expires_at__lte=now)
    if not expired_qs.exists():
        return 0
    count = 0
    with transaction.atomic():
        for res in expired_qs.select_for_update():
            if res.status != 'PENDING_PAYMENT':
                continue
            release_reservation_stock(res)
            res.status = 'EXPIRED'
            res.save(update_fields=['status', 'updated_at'])
            count += 1
    return count

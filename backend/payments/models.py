from django.db import models
from orders.models import Reservation


class PaymentTransaction(models.Model):
    CHANNEL_CHOICES = (
        ('STK_PUSH', 'M-Pesa STK Push'),
        ('C2B', 'M-Pesa C2B Paybill/Till'),
        ('MANUAL_TRANS_ID', 'Manual TransID Fallback'),
    )
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('MANUAL_REVIEW', 'Manual Review'),
        ('SUCCESS', 'Success'),
        ('CANCELLED', 'Cancelled'),
        ('FAILED', 'Failed'),
        ('TIMEOUT', 'Timeout'),
    )

    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='payments')
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default='STK_PUSH')
    checkout_request_id = models.CharField(max_length=100, unique=True, null=True, blank=True, db_index=True)
    mpesa_receipt_number = models.CharField(max_length=50, unique=True, null=True, blank=True, db_index=True)
    phone_number = models.CharField(max_length=15, blank=True)
    amount_kes = models.DecimalField(max_digits=10, decimal_places=2)
    result_code = models.IntegerField(null=True, blank=True)
    result_desc = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', db_index=True)
    raw_payload = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.channel} {self.reservation.reference_code} ({self.status})"

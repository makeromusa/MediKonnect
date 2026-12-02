from django.contrib import admin
from .models import PaymentTransaction


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    """Immutable read-only M-Pesa audit log (7-year retention)."""
    list_display = ('reservation', 'channel', 'mpesa_receipt_number', 'checkout_request_id', 'amount_kes', 'result_code', 'status', 'created_at')
    list_filter = ('channel', 'status')
    search_fields = ('reservation__reference_code', 'mpesa_receipt_number', 'checkout_request_id', 'phone_number')
    readonly_fields = [f.name for f in PaymentTransaction._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

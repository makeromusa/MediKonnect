from django.contrib import admin
from .models import PrescriptionRecord, Reservation, ReservationItem


class ReservationItemInline(admin.TabularInline):
    model = ReservationItem
    extra = 0
    readonly_fields = ('inventory_item', 'quantity', 'unit_price_kes', 'subtotal_kes')


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('reference_code', 'patient', 'pharmacy', 'order_type', 'total_amount_kes', 'status', 'expires_at', 'created_at')
    list_filter = ('status', 'order_type', 'pharmacy__estate')
    search_fields = ('reference_code', 'patient__phone_number', 'pharmacy__name')
    inlines = [ReservationItemInline]


@admin.register(PrescriptionRecord)
class PrescriptionRecordAdmin(admin.ModelAdmin):
    """ODPC DPA 2019: Platform Admin sees metadata only; rx_image is strictly excluded."""
    list_display = ('reservation', 'fill_status', 'paper_rx_sighted', 'etims_receipt_no', 'reviewed_at', 'created_at')
    exclude = ('rx_image',)
    readonly_fields = ('reservation', 'rx_sha256', 'fill_status', 'rejection_reason', 'paper_rx_sighted', 'etims_receipt_no', 'reviewed_at', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

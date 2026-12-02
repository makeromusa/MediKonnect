from django.contrib import admin
from django.utils import timezone
from .models import GenericMolecule, InventoryItem, Medicine, PPBAuditLog, Pharmacy, Review


class PPBAuditLogInline(admin.TabularInline):
    model = PPBAuditLog
    extra = 1
    readonly_fields = ('created_at',)


@admin.register(Pharmacy)
class PharmacyAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'estate', 'ppb_premises_no', 'superintendent_name',
        'mpesa_shortcode', 'is_verified', 'indemnity_signed', 'ppb_expiry_date',
    )
    list_filter = ('is_verified', 'estate', 'shortcode_type', 'is_24_hours')
    search_fields = ('name', 'ppb_premises_no', 'superintendent_ppb_no', 'mpesa_shortcode')
    inlines = [PPBAuditLogInline]
    actions = ['approve_ppb_verification', 'suspend_pharmacy']

    @admin.action(description='Approve PPB Verification (Mark Live)')
    def approve_ppb_verification(self, request, queryset):
        for ph in queryset:
            ph.is_verified = True
            ph.verified_at = timezone.now()
            ph.save(update_fields=['is_verified', 'verified_at'])
            PPBAuditLog.objects.create(
                pharmacy=ph,
                admin=request.user,
                ppb_qr_checked=True,
                paybill_matched=True,
                gps_matched=True,
                indemnity_signed=ph.indemnity_signed,
                action='APPROVED',
                notes='Approved via Django Admin PPB Verification Gate',
            )

    @admin.action(description='Urgent Suspend Pharmacy (<5m SLA)')
    def suspend_pharmacy(self, request, queryset):
        for ph in queryset:
            ph.is_verified = False
            ph.save(update_fields=['is_verified'])
            PPBAuditLog.objects.create(
                pharmacy=ph,
                admin=request.user,
                action='SUSPENDED',
                notes='Suspended via Django Admin',
            )


@admin.register(GenericMolecule)
class GenericMoleculeAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ('molecule', 'brand_name', 'strength', 'dosage_form', 'schedule_class')
    list_filter = ('schedule_class', 'dosage_form')
    search_fields = ('molecule__name', 'brand_name')


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('medicine', 'pharmacy', 'price_kes', 'available_quantity', 'reserved_quantity', 'is_available', 'last_verified_at')
    list_filter = ('is_available', 'pharmacy__estate')


@admin.register(PPBAuditLog)
class PPBAuditLogAdmin(admin.ModelAdmin):
    list_display = ('pharmacy', 'admin', 'action', 'ppb_qr_checked', 'paybill_matched', 'gps_matched', 'created_at')
    readonly_fields = ('pharmacy', 'admin', 'ppb_qr_checked', 'paybill_matched', 'gps_matched', 'indemnity_signed', 'action', 'notes', 'created_at')

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('pharmacy', 'patient', 'rating', 'created_at')

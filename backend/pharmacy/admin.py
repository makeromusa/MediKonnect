from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from .models import GenericMolecule, InventoryItem, Medicine, PPBAuditLog, Pharmacy, Review


class PPBAuditLogInline(admin.TabularInline):
    model = PPBAuditLog
    extra = 1
    readonly_fields = ('created_at',)


@admin.register(Pharmacy)
class PharmacyAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'estate', 'ppb_premises_no', 'superintendent_name',
        'mpesa_shortcode', 'verification_badge', 'quick_action', 'ppb_expiry_date',
    )
    list_filter = ('is_verified', 'estate', 'shortcode_type', 'is_24_hours')
    search_fields = ('name', 'ppb_premises_no', 'superintendent_ppb_no', 'mpesa_shortcode')
    ordering = ('is_verified', 'name')
    inlines = [PPBAuditLogInline]
    actions = ['approve_ppb_verification', 'suspend_pharmacy']

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('<int:pk>/approve/', self.admin_site.admin_view(self.approve_one), name='pharmacy-approve'),
            path('<int:pk>/suspend/', self.admin_site.admin_view(self.suspend_one), name='pharmacy-suspend'),
        ]
        return custom + urls

    def approve_one(self, request, pk):
        ph = Pharmacy.objects.get(pk=pk)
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
            notes='Approved via 1-click Django Admin PPB Verification',
        )
        self.message_user(request, f"{ph.name} approved and published live.", messages.SUCCESS)
        return redirect(reverse('admin:pharmacy_pharmacy_changelist'))

    def suspend_one(self, request, pk):
        ph = Pharmacy.objects.get(pk=pk)
        ph.is_verified = False
        ph.save(update_fields=['is_verified'])
        PPBAuditLog.objects.create(
            pharmacy=ph,
            admin=request.user,
            action='SUSPENDED',
            notes='Suspended via 1-click Django Admin action',
        )
        self.message_user(request, f"{ph.name} suspended.", messages.WARNING)
        return redirect(reverse('admin:pharmacy_pharmacy_changelist'))

    @admin.display(description='PPB Status', ordering='is_verified')
    def verification_badge(self, obj):
        if obj.is_verified:
            return format_html('<span style="color:#198754;font-weight:600;">Verified</span>')
        return format_html('<span style="color:#dc3545;font-weight:600;">Pending Approval</span>')

    @admin.display(description='Action')
    def quick_action(self, obj):
        if obj.is_verified:
            url = reverse('admin:pharmacy-suspend', args=[obj.pk])
            return format_html('<a class="button" style="background:#dc3545;color:#fff;padding:3px 8px;border-radius:4px;text-decoration:none;" href="{}">Suspend</a>', url)
        url = reverse('admin:pharmacy-approve', args=[obj.pk])
        return format_html('<a class="button" style="background:#198754;color:#fff;padding:3px 8px;border-radius:4px;text-decoration:none;" href="{}">Approve</a>', url)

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
    list_display = ('name', 'medicine_count')
    search_fields = ('name',)
    ordering = ('name',)

    @admin.display(description='Catalog SKUs')
    def medicine_count(self, obj):
        return obj.medicines.count()


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ('molecule', 'brand_name', 'strength', 'dosage_form', 'schedule_class', 'requires_prescription')
    list_filter = ('schedule_class', 'dosage_form')
    search_fields = ('molecule__name', 'brand_name')
    ordering = ('molecule__name', 'brand_name')


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('medicine', 'pharmacy', 'price_kes', 'available_quantity', 'reserved_quantity', 'is_available', 'last_verified_at')
    list_filter = ('is_available', 'pharmacy__estate', 'medicine__schedule_class')
    search_fields = ('medicine__molecule__name', 'medicine__brand_name', 'pharmacy__name')
    ordering = ('-last_verified_at',)


@admin.register(PPBAuditLog)
class PPBAuditLogAdmin(admin.ModelAdmin):
    list_display = ('pharmacy', 'admin', 'action', 'ppb_qr_checked', 'paybill_matched', 'gps_matched', 'created_at')
    list_filter = ('action', 'ppb_qr_checked', 'paybill_matched')
    search_fields = ('pharmacy__name', 'notes')
    date_hierarchy = 'created_at'
    readonly_fields = ('pharmacy', 'admin', 'ppb_qr_checked', 'paybill_matched', 'gps_matched', 'indemnity_signed', 'action', 'notes', 'created_at')

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('pharmacy', 'patient', 'rating', 'comment', 'created_at')
    list_filter = ('rating',)
    search_fields = ('pharmacy__name', 'patient__phone_number', 'comment')

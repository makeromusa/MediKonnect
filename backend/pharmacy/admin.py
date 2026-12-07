from django.contrib import admin, messages
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from .models import (
    GenericMolecule,
    InventoryItem,
    Medicine,
    PPBAuditLog,
    PendingPharmacy,
    Pharmacy,
    Review,
)


class PPBAuditLogInline(admin.TabularInline):
    model = PPBAuditLog
    extra = 0
    readonly_fields = ('admin', 'action', 'ppb_qr_checked', 'paybill_matched', 'gps_matched', 'indemnity_signed', 'notes', 'created_at')
    can_delete = False


@admin.register(PendingPharmacy)
class PendingPharmacyAdmin(admin.ModelAdmin):
    """Dedicated queue for unverified pharmacy onboarding requests (Human-in-the-Loop required)."""
    list_display = (
        'name', 'estate', 'ppb_premises_no', 'superintendent_name',
        'mpesa_shortcode', 'indemnity_signed', 'created_at', 'review_button',
    )
    list_filter = ('estate', 'shortcode_type', 'indemnity_signed')
    search_fields = ('name', 'ppb_premises_no', 'superintendent_ppb_no', 'mpesa_shortcode')
    ordering = ('-created_at',)
    actions = None
    readonly_fields = [f.name for f in Pharmacy._meta.fields]

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_verified=False)

    def has_add_permission(self, request):
        return False

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('<int:pk>/review/', self.admin_site.admin_view(self.review_application), name='pharmacy-review'),
        ]
        return custom + urls

    def review_application(self, request, pk):
        ph = get_object_or_404(Pharmacy, pk=pk)
        if request.method == 'POST':
            decision = request.POST.get('decision')
            notes = (request.POST.get('notes') or '').strip()
            ppb_qr = request.POST.get('ppb_qr_checked') == 'on'
            sup_ok = request.POST.get('superintendent_checked') == 'on'
            paybill_ok = request.POST.get('paybill_matched') == 'on'
            gps_ok = request.POST.get('gps_matched') == 'on'

            if decision == 'APPROVE':
                if not (ppb_qr and sup_ok and paybill_ok and gps_ok):
                    self.message_user(
                        request,
                        'All 4 PPB & M-Pesa verification checks must be confirmed before approving.',
                        messages.ERROR,
                    )
                else:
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
                        notes=notes or 'Approved after full PPB & M-Pesa review',
                    )
                    self.message_user(request, f"{ph.name} verified and published live.", messages.SUCCESS)
                    return redirect(reverse('admin:pharmacy_pendingpharmacy_changelist'))
            elif decision == 'REJECT':
                if not notes:
                    self.message_user(request, 'Please enter a rejection reason in Inspector Notes.', messages.ERROR)
                else:
                    ph.is_verified = False
                    ph.save(update_fields=['is_verified'])
                    PPBAuditLog.objects.create(
                        pharmacy=ph,
                        admin=request.user,
                        ppb_qr_checked=ppb_qr,
                        paybill_matched=paybill_ok,
                        gps_matched=gps_ok,
                        indemnity_signed=ph.indemnity_signed,
                        action='REJECTED',
                        notes=notes,
                    )
                    self.message_user(request, f"{ph.name} application marked as rejected.", messages.WARNING)
                    return redirect(reverse('admin:pharmacy_pendingpharmacy_changelist'))

        context = {
            **self.admin_site.each_context(request),
            'title': f'Review Application: {ph.name}',
            'pharmacy': ph,
            'audit_logs': ph.ppb_audit_logs.select_related('admin').order_by('-created_at'),
        }
        return TemplateResponse(request, 'admin/pharmacy/review_application.html', context)

    @admin.display(description='Human Review')
    def review_button(self, obj):
        url = reverse('admin:pharmacy-review', args=[obj.pk])
        return format_html(
            '<a class="button" style="background:#19376d;color:#fff;padding:4px 10px;border-radius:4px;text-decoration:none;" href="{}">Review Details</a>',
            url,
        )


@admin.register(Pharmacy)
class PharmacyAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'estate', 'ppb_premises_no', 'superintendent_name',
        'mpesa_shortcode', 'verified_at', 'ppb_expiry_date', 'suspend_button',
    )
    list_filter = ('estate', 'shortcode_type', 'is_24_hours')
    search_fields = ('name', 'ppb_premises_no', 'superintendent_ppb_no', 'mpesa_shortcode')
    ordering = ('name',)
    readonly_fields = ('is_verified', 'verified_at', 'created_at')
    actions = ['edit_selected_pharmacy']
    inlines = [PPBAuditLogInline]

    @admin.action(description='Edit selected pharmacy')
    def edit_selected_pharmacy(self, request, queryset):
        ph = queryset.first()
        if not ph:
            return
        if queryset.count() > 1:
            self.message_user(request, 'Opening the first selected pharmacy for editing.', messages.INFO)
        return redirect(reverse('admin:pharmacy_pharmacy_change', args=[ph.pk]))

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_verified=True)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('<int:pk>/suspend/', self.admin_site.admin_view(self.suspend_one), name='pharmacy-suspend'),
        ]
        return custom + urls

    def suspend_one(self, request, pk):
        ph = get_object_or_404(Pharmacy, pk=pk)
        ph.is_verified = False
        ph.save(update_fields=['is_verified'])
        PPBAuditLog.objects.create(
            pharmacy=ph,
            admin=request.user,
            action='SUSPENDED',
            notes='Suspended via Django Admin',
        )
        self.message_user(request, f"{ph.name} suspended and moved back to Verification Requests.", messages.WARNING)
        return redirect(reverse('admin:pharmacy_pharmacy_changelist'))

    @admin.display(description='Action')
    def suspend_button(self, obj):
        url = reverse('admin:pharmacy-suspend', args=[obj.pk])
        return format_html(
            '<a class="button" style="background:#dc3545;color:#fff;padding:3px 8px;border-radius:4px;text-decoration:none;" href="{}">Suspend</a>',
            url,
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

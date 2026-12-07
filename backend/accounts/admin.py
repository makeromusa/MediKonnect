from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse
from .models import PatientUser, PharmacyAccountUser, PlatformAdminUser


class RoleScopedUserAdmin(BaseUserAdmin):
    list_display = ('username', 'display_name', 'phone_number', 'is_active', 'date_joined')
    list_filter = ('is_active',)
    search_fields = ('username', 'display_name', 'phone_number')
    ordering = ('-date_joined',)
    actions = ['edit_selected']
    fieldsets = BaseUserAdmin.fieldsets + (
        ('MediKonnect Profile', {'fields': ('role', 'phone_number', 'display_name')}),
    )

    @admin.action(description='Edit selected account')
    def edit_selected(self, request, queryset):
        obj = queryset.first()
        if not obj:
            return
        if queryset.count() > 1:
            self.message_user(request, 'Opening the first selected account for editing.', messages.INFO)
        url_name = f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_change"
        return redirect(reverse(url_name, args=[obj.pk]))


@admin.register(PatientUser)
class PatientUserAdmin(RoleScopedUserAdmin):
    def get_queryset(self, request):
        return super().get_queryset(request).filter(role='PATIENT', is_superuser=False)


@admin.register(PharmacyAccountUser)
class PharmacyAccountUserAdmin(RoleScopedUserAdmin):
    def get_queryset(self, request):
        return super().get_queryset(request).filter(role='PHARMACY', is_superuser=False)


@admin.register(PlatformAdminUser)
class PlatformAdminUserAdmin(RoleScopedUserAdmin):
    list_display = ('username', 'display_name', 'phone_number', 'is_staff', 'is_superuser', 'is_active')

    def get_queryset(self, request):
        return super().get_queryset(request).filter(Q(role='ADMIN') | Q(is_superuser=True))

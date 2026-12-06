from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Q
from .models import PatientUser, PharmacyAccountUser, PlatformAdminUser


class RoleScopedUserAdmin(BaseUserAdmin):
    list_display = ('username', 'display_name', 'phone_number', 'is_active', 'date_joined')
    list_filter = ('is_active',)
    search_fields = ('username', 'display_name', 'phone_number')
    ordering = ('-date_joined',)
    fieldsets = BaseUserAdmin.fieldsets + (
        ('MediKonnect Profile', {'fields': ('role', 'phone_number', 'display_name')}),
    )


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

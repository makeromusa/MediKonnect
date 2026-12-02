from rest_framework.permissions import BasePermission


class IsPatient(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'PATIENT')


class IsVerifiedPharmacy(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 'PHARMACY'
            and hasattr(request.user, 'pharmacy')
            and request.user.pharmacy.is_verified
        )


class IsReservationPharmacy(IsVerifiedPharmacy):
    def has_object_permission(self, request, view, obj):
        return obj.pharmacy_id == request.user.pharmacy.id


class IsPlatformAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.role == 'ADMIN' or request.user.is_superuser)
        )

from django import template
from accounts.models import User
from orders.models import Reservation
from pharmacy.models import Pharmacy

register = template.Library()


@register.simple_tag
def get_admin_kpis():
    return {
        'pending_pharmacies': Pharmacy.objects.filter(is_verified=False).count(),
        'verified_pharmacies': Pharmacy.objects.filter(is_verified=True).count(),
        'patients': User.objects.filter(role='PATIENT', is_superuser=False).count(),
        'active_reservations': Reservation.objects.filter(
            status__in=['PENDING_RX', 'PENDING_PAYMENT', 'MANUAL_REVIEW', 'CONFIRMED']
        ).count(),
    }

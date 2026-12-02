import json
from datetime import timedelta
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from accounts.permissions import IsPatient, IsReservationPharmacy, IsVerifiedPharmacy
from pharmacy.models import InventoryItem, Pharmacy
from .models import PrescriptionRecord, Reservation, ReservationItem, release_expired_holds
from .serializers import ReservationSerializer
from .supabase_storage import get_rx_signed_url, upload_rx_to_supabase


class ReservationViewSet(viewsets.ModelViewSet):
    serializer_class = ReservationSerializer
    http_method_names = ['get', 'post', 'patch']

    def get_queryset(self):
        release_expired_holds()
        user = self.request.user
        qs = Reservation.objects.select_related('pharmacy', 'patient', 'prescription').prefetch_related(
            'items__inventory_item__medicine__molecule'
        )
        if user.role == 'PHARMACY' and hasattr(user, 'pharmacy'):
            return qs.filter(pharmacy=user.pharmacy).order_by('-created_at')
        if user.role == 'ADMIN' or user.is_superuser:
            return qs.order_by('-created_at')
        return qs.filter(patient=user).order_by('-created_at')

    def get_permissions(self):
        if self.action == 'create':
            return [IsPatient()]
        return [permissions.IsAuthenticated()]

    @transaction.atomic
    def create(self, request):
        release_expired_holds()

        # Anti-griefing check: max 3 expired holds in 24h
        recent_expired = Reservation.objects.filter(
            patient=request.user,
            status='EXPIRED',
            created_at__gte=timezone.now() - timedelta(hours=24),
        ).count()
        if recent_expired >= 3:
            return Response(
                {'detail': 'Reservation limit reached due to repeated expired holds. Try again later.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        pharmacy_id = request.data.get('pharmacy_id')
        raw_items = request.data.get('items', [])
        if isinstance(raw_items, str):
            raw_items = json.loads(raw_items)

        if not pharmacy_id or not raw_items:
            return Response({'detail': 'pharmacy_id and items are required.'}, status=status.HTTP_400_BAD_REQUEST)

        pharmacy = Pharmacy.objects.filter(pk=pharmacy_id, is_verified=True).first()
        if not pharmacy:
            return Response({'detail': 'Verified pharmacy not found.'}, status=status.HTTP_404_NOT_FOUND)
        if not pharmacy.is_open_now():
            return Response({'detail': 'This pharmacy is currently closed.'}, status=status.HTTP_400_BAD_REQUEST)

        item_ids = [int(i['inventory_item_id']) for i in raw_items]
        inv_map = {
            inv.id: inv
            for inv in InventoryItem.objects.select_for_update().select_related('medicine__molecule').filter(
                id__in=item_ids, pharmacy=pharmacy, is_available=True
            )
        }
        if len(inv_map) != len(set(item_ids)):
            return Response(
                {'detail': 'All items must belong to the same verified pharmacy and be available.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        has_pom = False
        has_otc = False
        total = Decimal('0.00')
        items_data = []

        for entry in raw_items:
            inv = inv_map[int(entry['inventory_item_id'])]
            qty = int(entry.get('quantity', 1))
            if qty <= 0 or qty > 5:
                return Response({'detail': 'Quantity must be between 1 and 5 packs per item.'}, status=status.HTTP_400_BAD_REQUEST)
            if inv.medicine.schedule_class == 'CONTROLLED_BLOCKED':
                return Response({'detail': 'Controlled narcotics cannot be reserved online.'}, status=status.HTTP_400_BAD_REQUEST)
            if inv.available_quantity < qty:
                return Response(
                    {'detail': f'Insufficient stock for {inv.medicine.molecule.name}. Available: {inv.available_quantity}.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if inv.medicine.requires_prescription:
                has_pom = True
            else:
                has_otc = True
            subtotal = inv.price_kes * qty
            total += subtotal
            items_data.append((inv, qty, subtotal))

        rx_image = request.FILES.get('prescription_image')
        dpa_consent = str(request.data.get('dpa_consent', 'false')).lower() in ('true', '1', 'yes')
        if has_pom and (not rx_image or not dpa_consent):
            return Response(
                {'detail': 'Prescription image and ODPC DPA 2019 consent are required for POM medicines.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order_type = 'MIXED' if (has_pom and has_otc) else ('POM' if has_pom else 'OTC')
        initial_status = 'PENDING_RX' if has_pom else 'PENDING_PAYMENT'
        expires_at = None if has_pom else timezone.now() + timedelta(minutes=12)

        reservation = Reservation.objects.create(
            patient=request.user,
            pharmacy=pharmacy,
            order_type=order_type,
            total_amount_kes=total,
            status=initial_status,
            expires_at=expires_at,
            dpa_consent_at=timezone.now() if dpa_consent else None,
        )

        for inv, qty, subtotal in items_data:
            ReservationItem.objects.create(
                reservation=reservation,
                inventory_item=inv,
                quantity=qty,
                unit_price_kes=inv.price_kes,
                subtotal_kes=subtotal,
            )
            if not has_pom:
                inv.available_quantity -= qty
                inv.reserved_quantity += qty
                inv.save(update_fields=['available_quantity', 'reserved_quantity', 'updated_at'])

        if rx_image:
            storage_path = upload_rx_to_supabase(rx_image, f"{reservation.reference_code}/{rx_image.name}")
            PrescriptionRecord.objects.create(
                reservation=reservation,
                rx_image=None if storage_path else rx_image,
                rx_storage_path=storage_path or '',
            )

        return Response(ReservationSerializer(reservation).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='review-rx', permission_classes=[IsVerifiedPharmacy])
    @transaction.atomic
    def review_rx(self, request, pk=None):
        reservation = self.get_object()
        if reservation.pharmacy_id != request.user.pharmacy.id:
            return Response({'detail': 'Not your pharmacy reservation.'}, status=status.HTTP_403_FORBIDDEN)
        if reservation.status != 'PENDING_RX':
            return Response({'detail': 'Reservation is not pending Rx review.'}, status=status.HTTP_400_BAD_REQUEST)

        decision = request.data.get('decision', 'APPROVED').upper()
        rx = reservation.prescription
        rx.reviewed_at = timezone.now()

        if decision == 'REJECTED':
            rx.rejection_reason = request.data.get('rejection_reason', 'Prescription invalid or illegible.')
            rx.save(update_fields=['rejection_reason', 'reviewed_at'])
            reservation.status = 'CANCELLED'
            reservation.save(update_fields=['status', 'updated_at'])
            return Response(ReservationSerializer(reservation).data)

        rx.fill_status = 'PARTIAL' if decision == 'PARTIAL' else 'FULL'
        rx.save(update_fields=['fill_status', 'reviewed_at'])

        for item in reservation.items.select_related('inventory_item').all():
            inv = InventoryItem.objects.select_for_update().get(pk=item.inventory_item_id)
            if inv.available_quantity < item.quantity:
                return Response(
                    {'detail': f'Insufficient stock for {inv.medicine.molecule.name}.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            inv.available_quantity -= item.quantity
            inv.reserved_quantity += item.quantity
            inv.save(update_fields=['available_quantity', 'reserved_quantity', 'updated_at'])

        reservation.status = 'PENDING_PAYMENT'
        reservation.expires_at = timezone.now() + timedelta(minutes=12)
        reservation.save(update_fields=['status', 'expires_at', 'updated_at'])
        return Response(ReservationSerializer(reservation).data)

    @action(detail=True, methods=['post'], url_path='dispense', permission_classes=[IsReservationPharmacy])
    @transaction.atomic
    def dispense(self, request, pk=None):
        reservation = self.get_object()
        if reservation.status != 'CONFIRMED':
            return Response({'detail': 'Only CONFIRMED reservations can be dispensed.'}, status=status.HTTP_400_BAD_REQUEST)

        pin = str(request.data.get('pickup_pin', ''))
        if not reservation.check_pickup_pin(pin):
            return Response({'detail': 'Invalid 4-digit Pickup PIN.'}, status=status.HTTP_400_BAD_REQUEST)

        if reservation.order_type in ('POM', 'MIXED'):
            paper_sighted = str(request.data.get('paper_rx_sighted', 'false')).lower() in ('true', '1', 'yes')
            if not paper_sighted:
                return Response(
                    {'detail': 'You must confirm the original paper prescription was sighted at counter.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            rx = reservation.prescription
            rx.paper_rx_sighted = True
            rx.etims_receipt_no = request.data.get('etims_receipt_no', '')
            rx.save(update_fields=['paper_rx_sighted', 'etims_receipt_no'])

        for item in reservation.items.select_related('inventory_item').all():
            inv = InventoryItem.objects.select_for_update().get(pk=item.inventory_item_id)
            inv.reserved_quantity = max(0, inv.reserved_quantity - item.quantity)
            inv.save(update_fields=['reserved_quantity', 'updated_at'])

        reservation.status = 'DISPENSED'
        reservation.save(update_fields=['status', 'updated_at'])
        return Response(ReservationSerializer(reservation).data)

    @action(detail=True, methods=['get'], url_path='rx-url')
    def rx_url(self, request, pk=None):
        """ODPC DPA 2019: Only owning Patient or target Pharmacy Superintendent can request a 10-min signed URL (Admin blocked)."""
        reservation = self.get_object()
        is_owner_patient = reservation.patient_id == request.user.id
        is_target_pharmacy = hasattr(request.user, 'pharmacy') and reservation.pharmacy_id == request.user.pharmacy.id
        if not (is_owner_patient or is_target_pharmacy):
            return Response({'detail': 'ODPC Access Denied: Admins cannot view patient prescriptions.'}, status=status.HTTP_403_FORBIDDEN)

        rx = getattr(reservation, 'prescription', None)
        if not rx:
            return Response({'detail': 'No prescription attached.'}, status=status.HTTP_404_NOT_FOUND)
        if rx.rx_storage_path:
            signed = get_rx_signed_url(rx.rx_storage_path, expires_in=600)
            if signed:
                return Response({'signed_url': signed, 'expires_in_seconds': 600, 'storage': 'supabase_private'})
        if rx.rx_image:
            return Response({'signed_url': request.build_absolute_uri(rx.rx_image.url), 'expires_in_seconds': 600, 'storage': 'local_fallback'})
        return Response({'detail': 'Prescription file unavailable.'}, status=status.HTTP_404_NOT_FOUND)

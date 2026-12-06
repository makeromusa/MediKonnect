from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.pagination import PageNumberPagination
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import IsPatient, IsVerifiedPharmacy
from orders.models import Reservation, release_expired_holds
from .counties import COUNTY_LOCATIONS
from .models import GenericMolecule, InventoryItem, Medicine, Review, classify_schedule_class
from .serializers import (
    MedicineSearchSerializer,
    MedicineSerializer,
    PharmacyInventorySerializer,
    ReviewSerializer,
    haversine_km,
)


class CountyListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response([county for county, _, _, _ in COUNTY_LOCATIONS])


class MedicineSearchPagination(PageNumberPagination):
    page_size = 100


class MedicineCatalogListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    queryset = Medicine.objects.select_related('molecule').exclude(schedule_class='CONTROLLED_BLOCKED').order_by('molecule__name')
    serializer_class = MedicineSerializer
    pagination_class = MedicineSearchPagination


class MedicineSearchView(generics.ListAPIView):
    """Strict pull-only search: requires q >= 3 chars, zero recommendations, excludes CONTROLLED_BLOCKED."""
    permission_classes = [permissions.AllowAny]
    serializer_class = MedicineSearchSerializer
    pagination_class = MedicineSearchPagination

    def list(self, request, *args, **kwargs):
        q = request.query_params.get('q', '').strip()
        if len(q) < 3:
            return Response(
                {'results': [], 'detail': 'Enter at least 3 characters to search.'},
                status=status.HTTP_200_OK,
            )
        release_expired_holds()
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        q = self.request.query_params.get('q', '').strip()
        estate = self.request.query_params.get('estate', '').strip()
        open_now = self.request.query_params.get('open_now', '').lower() in ('true', '1')

        qs = (
            InventoryItem.objects.select_related('medicine__molecule', 'pharmacy')
            .filter(pharmacy__is_verified=True)
            .exclude(medicine__schedule_class='CONTROLLED_BLOCKED')
            .filter(Q(medicine__molecule__name__icontains=q) | Q(medicine__brand_name__icontains=q))
            .order_by('price_kes')
        )
        if estate:
            qs = qs.filter(
                Q(pharmacy__estate__icontains=estate)
                | Q(pharmacy__ward__icontains=estate)
                | Q(pharmacy__address__icontains=estate)
            )
        if open_now:
            open_ids = [inv.id for inv in qs if inv.pharmacy.is_open_now()]
            qs = qs.filter(id__in=open_ids)

        lat = self.request.query_params.get('lat')
        lng = self.request.query_params.get('lng')
        if lat and lng:
            try:
                lat_f, lng_f = float(lat), float(lng)
                items = list(qs)
                items.sort(key=lambda inv: (haversine_km(lat_f, lng_f, inv.pharmacy.latitude, inv.pharmacy.longitude), inv.price_kes))
                return items
            except (TypeError, ValueError):
                pass
        return qs


class PharmacyInventoryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsVerifiedPharmacy]
    serializer_class = PharmacyInventorySerializer

    def get_queryset(self):
        release_expired_holds()
        return InventoryItem.objects.select_related('medicine__molecule').filter(
            pharmacy=self.request.user.pharmacy
        ).order_by('medicine__molecule__name')

    def perform_create(self, serializer):
        serializer.save(pharmacy=self.request.user.pharmacy, last_verified_at=timezone.now())

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        molecule_name = (data.get('molecule_name') or '').strip()
        if molecule_name and not data.get('medicine'):
            schedule_class = classify_schedule_class(molecule_name, data.get('schedule_class', 'OTC'))
            if schedule_class == 'CONTROLLED_BLOCKED':
                return Response(
                    {'detail': 'Controlled narcotics/psychotropics are strictly blocked under PPB Cap 244 & Cap 245.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            molecule, _ = GenericMolecule.objects.get_or_create(name=molecule_name.title())
            med, _ = Medicine.objects.get_or_create(
                molecule=molecule,
                brand_name=(data.get('brand_name') or '').strip(),
                dosage_form=(data.get('dosage_form') or 'Tablet').strip(),
                strength=(data.get('strength') or '').strip(),
                defaults={'schedule_class': schedule_class},
            )
            data['medicine'] = med.id

        med_id = data.get('medicine')
        if med_id and InventoryItem.objects.filter(pharmacy=request.user.pharmacy, medicine_id=med_id).exists():
            return Response(
                {'detail': 'This medicine is already in your inventory. Use the table actions to update stock.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        serializer.save(last_verified_at=timezone.now())

    @action(detail=True, methods=['post'], url_path='confirm-accurate')
    def confirm_accurate(self, request, pk=None):
        item = self.get_object()
        item.last_verified_at = timezone.now()
        item.save(update_fields=['last_verified_at', 'updated_at'])
        return Response(PharmacyInventorySerializer(item).data)

    @action(detail=True, methods=['post'], url_path='toggle-oos')
    def toggle_oos(self, request, pk=None):
        item = self.get_object()
        item.is_available = not item.is_available
        item.last_verified_at = timezone.now()
        item.save(update_fields=['is_available', 'last_verified_at', 'updated_at'])
        return Response(PharmacyInventorySerializer(item).data)

    @action(detail=True, methods=['post'], url_path='decrement-walkin')
    def decrement_walkin(self, request, pk=None):
        item = self.get_object()
        if item.available_quantity > 0:
            item.available_quantity -= 1
            if item.available_quantity == 0:
                item.is_available = False
            item.last_verified_at = timezone.now()
            item.save(update_fields=['available_quantity', 'is_available', 'last_verified_at', 'updated_at'])
        return Response(PharmacyInventorySerializer(item).data)


class PharmacyStatsView(APIView):
    permission_classes = [IsVerifiedPharmacy]

    def get(self, request):
        release_expired_holds()
        pharmacy = request.user.pharmacy
        qs = Reservation.objects.filter(pharmacy=pharmacy)
        low_stock = InventoryItem.objects.filter(pharmacy=pharmacy, available_quantity__lte=2).count()
        return Response({
            'pharmacy_name': pharmacy.name,
            'is_open_now': pharmacy.is_open_now(),
            'pending_rx_count': qs.filter(status='PENDING_RX').count(),
            'active_locks_count': qs.filter(status='PENDING_PAYMENT').count(),
            'manual_review_count': qs.filter(status='MANUAL_REVIEW').count(),
            'confirmed_count': qs.filter(status='CONFIRMED').count(),
            'dispensed_count': qs.filter(status='DISPENSED').count(),
            'low_stock_count': low_stock,
        })


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    http_method_names = ['get', 'post']

    def get_permissions(self):
        return [IsPatient()] if self.action == 'create' else [permissions.AllowAny()]

    def get_queryset(self):
        qs = Review.objects.select_related('patient', 'pharmacy').order_by('-created_at')
        pharmacy_id = self.request.query_params.get('pharmacy')
        return qs.filter(pharmacy_id=pharmacy_id) if pharmacy_id else qs

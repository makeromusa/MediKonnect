import math
from django.db.models import Avg
from django.utils import timezone
from rest_framework import serializers
from .models import InventoryItem, Medicine, Pharmacy, Review


def haversine_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp = math.radians(float(lat2) - float(lat1))
    dl = math.radians(float(lng2) - float(lng1))
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


class MedicineSerializer(serializers.ModelSerializer):
    molecule_name = serializers.CharField(source='molecule.name', read_only=True)
    requires_prescription = serializers.BooleanField(read_only=True)

    class Meta:
        model = Medicine
        fields = [
            'id', 'molecule', 'molecule_name', 'brand_name',
            'dosage_form', 'strength', 'schedule_class', 'requires_prescription',
        ]


class PublicPharmacyCardSerializer(serializers.ModelSerializer):
    avg_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    is_open_now = serializers.SerializerMethodField()

    class Meta:
        model = Pharmacy
        fields = [
            'id', 'name', 'estate', 'ward', 'address', 'latitude', 'longitude',
            'ppb_premises_no', 'superintendent_name', 'verified_at', 'ppb_expiry_date',
            'is_verified', 'is_open_now', 'opens_at', 'closes_at', 'is_24_hours',
            'avg_rating', 'review_count',
        ]

    def get_avg_rating(self, obj):
        val = obj.reviews.aggregate(avg=Avg('rating'))['avg']
        return round(val, 1) if val else None

    def get_review_count(self, obj):
        return obj.reviews.count()

    def get_is_open_now(self, obj):
        return obj.is_open_now()


class MedicineSearchSerializer(serializers.ModelSerializer):
    medicine = MedicineSerializer(read_only=True)
    pharmacy = PublicPharmacyCardSerializer(read_only=True)
    stock_badge = serializers.SerializerMethodField()
    freshness_label = serializers.SerializerMethodField()
    freshness_color = serializers.SerializerMethodField()
    distance_km = serializers.SerializerMethodField()

    class Meta:
        model = InventoryItem
        fields = [
            'id', 'medicine', 'pharmacy', 'price_kes',
            'available_quantity', 'is_available', 'stock_badge',
            'last_verified_at', 'freshness_label', 'freshness_color',
            'distance_km',
        ]

    def get_distance_km(self, obj):
        request = self.context.get('request')
        if not request:
            return None
        try:
            lat = request.query_params.get('lat')
            lng = request.query_params.get('lng')
            if lat is None or lng is None or lat == '' or lng == '':
                return None
            return haversine_km(lat, lng, obj.pharmacy.latitude, obj.pharmacy.longitude)
        except (TypeError, ValueError):
            return None

    def get_stock_badge(self, obj):
        if not obj.is_available or obj.available_quantity == 0:
            return 'OUT_OF_STOCK'
        if obj.available_quantity <= 2:
            return 'LOW_STOCK'
        return 'IN_STOCK'

    def get_freshness_label(self, obj):
        mins = max(0, int((timezone.now() - obj.last_verified_at).total_seconds() // 60))
        if mins < 60:
            return f"Stock verified {mins} min(s) ago"
        hrs = mins // 60
        return f"Stock verified {hrs} hr(s) ago"

    def get_freshness_color(self, obj):
        hrs = (timezone.now() - obj.last_verified_at).total_seconds() / 3600.0
        if hrs < 2:
            return 'success'
        if hrs <= 6:
            return 'warning'
        return 'secondary'


class PharmacyInventorySerializer(serializers.ModelSerializer):
    medicine_detail = MedicineSerializer(source='medicine', read_only=True)

    class Meta:
        model = InventoryItem
        fields = [
            'id', 'medicine', 'medicine_detail', 'price_kes',
            'available_quantity', 'reserved_quantity', 'is_available',
            'last_verified_at', 'updated_at',
        ]
        read_only_fields = ['reserved_quantity', 'last_verified_at', 'updated_at']


class ReviewSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.display_name', read_only=True)

    class Meta:
        model = Review
        fields = ['id', 'reservation', 'pharmacy', 'patient_name', 'rating', 'comment', 'created_at']
        read_only_fields = ['pharmacy', 'created_at']

    def validate_rating(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError('Rating must be between 1 and 5.')
        return value

    def validate_reservation(self, res):
        request = self.context['request']
        if res.patient_id != request.user.id:
            raise serializers.ValidationError('You can only review your own reservations.')
        if res.status != 'DISPENSED':
            raise serializers.ValidationError('Only DISPENSED reservations can be reviewed.')
        if hasattr(res, 'review'):
            raise serializers.ValidationError('This reservation has already been reviewed.')
        return res

    def create(self, validated_data):
        res = validated_data['reservation']
        return Review.objects.create(
            patient=self.context['request'].user,
            pharmacy=res.pharmacy,
            **validated_data,
        )

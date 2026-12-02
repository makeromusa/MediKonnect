from rest_framework import serializers
from .models import PrescriptionRecord, Reservation, ReservationItem


class ReservationItemSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(source='inventory_item.medicine.molecule.name', read_only=True)
    brand_name = serializers.CharField(source='inventory_item.medicine.brand_name', read_only=True)
    strength = serializers.CharField(source='inventory_item.medicine.strength', read_only=True)
    schedule_class = serializers.CharField(source='inventory_item.medicine.schedule_class', read_only=True)

    class Meta:
        model = ReservationItem
        fields = [
            'id', 'inventory_item', 'medicine_name', 'brand_name',
            'strength', 'schedule_class', 'quantity', 'unit_price_kes', 'subtotal_kes',
        ]


class PrescriptionRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrescriptionRecord
        fields = [
            'id', 'rx_image', 'rx_sha256', 'fill_status',
            'rejection_reason', 'paper_rx_sighted', 'etims_receipt_no', 'reviewed_at',
        ]


class ReservationSerializer(serializers.ModelSerializer):
    items = ReservationItemSerializer(many=True, read_only=True)
    prescription = PrescriptionRecordSerializer(read_only=True)
    pharmacy_name = serializers.CharField(source='pharmacy.name', read_only=True)
    pharmacy_estate = serializers.CharField(source='pharmacy.estate', read_only=True)
    pharmacy_address = serializers.CharField(source='pharmacy.address', read_only=True)
    pharmacy_phone = serializers.CharField(source='pharmacy.phone_number', read_only=True)
    mpesa_shortcode = serializers.CharField(source='pharmacy.mpesa_shortcode', read_only=True)
    shortcode_type = serializers.CharField(source='pharmacy.shortcode_type', read_only=True)
    patient_name = serializers.CharField(source='patient.display_name', read_only=True)
    has_review = serializers.SerializerMethodField()

    class Meta:
        model = Reservation
        fields = [
            'id', 'reference_code', 'patient_name', 'pharmacy', 'pharmacy_name',
            'pharmacy_estate', 'pharmacy_address', 'pharmacy_phone',
            'mpesa_shortcode', 'shortcode_type', 'order_type',
            'total_amount_kes', 'status', 'pickup_pin_display',
            'expires_at', 'dpa_consent_at', 'items', 'prescription',
            'has_review', 'created_at', 'updated_at',
        ]

    def get_has_review(self, obj):
        return hasattr(obj, 'review')

from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from pharmacy.counties import COUNTY_LOCATIONS
from pharmacy.models import Pharmacy
from .models import User

COUNTY_COORDS = {county.lower(): (lat, lng) for county, _, lat, lng in COUNTY_LOCATIONS}


def normalize_kenyan_phone(phone: str) -> str:
    digits = ''.join(ch for ch in str(phone) if ch.isdigit())
    if digits.startswith('0') and len(digits) == 10:
        return '254' + digits[1:]
    if digits.startswith('254') and len(digits) == 12:
        return digits
    raise serializers.ValidationError('Enter a valid Kenyan phone number (e.g. 0712345678 or 254712345678).')


class UserSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()
    is_verified = serializers.SerializerMethodField()
    pharmacy_id = serializers.SerializerMethodField()
    pharmacy_name = serializers.SerializerMethodField()
    pharmacy_ppb_no = serializers.SerializerMethodField()
    pharmacy_estate = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'display_name', 'role', 'phone_number',
            'is_verified', 'pharmacy_id', 'pharmacy_name', 'pharmacy_ppb_no', 'pharmacy_estate',
        ]

    def get_display_name(self, obj):
        if obj.role == 'PHARMACY' and hasattr(obj, 'pharmacy'):
            if not obj.display_name or obj.display_name == obj.phone_number:
                return obj.pharmacy.superintendent_name or obj.pharmacy.name
        return obj.display_name or obj.username

    def get_is_verified(self, obj):
        if obj.role == 'PHARMACY' and hasattr(obj, 'pharmacy'):
            return obj.pharmacy.is_verified
        return True

    def get_pharmacy_id(self, obj):
        return obj.pharmacy.id if hasattr(obj, 'pharmacy') else None

    def get_pharmacy_name(self, obj):
        return obj.pharmacy.name if hasattr(obj, 'pharmacy') else None

    def get_pharmacy_ppb_no(self, obj):
        return obj.pharmacy.ppb_premises_no if hasattr(obj, 'pharmacy') else None

    def get_pharmacy_estate(self, obj):
        return obj.pharmacy.estate if hasattr(obj, 'pharmacy') else None


class RegisterSerializer(serializers.Serializer):
    # ODPC Data Minimization: Patient only needs phone_number, password, display_name
    phone_number = serializers.CharField(max_length=15)
    password = serializers.CharField(write_only=True, min_length=6)
    display_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=['PATIENT', 'PHARMACY'], default='PATIENT')

    # Pharmacy-only onboarding fields
    pharmacy_name = serializers.CharField(max_length=150, required=False)
    estate = serializers.CharField(max_length=100, required=False)
    ward = serializers.CharField(max_length=100, required=False, allow_blank=True)
    address = serializers.CharField(max_length=255, required=False, allow_blank=True)
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6, required=False)
    ppb_premises_no = serializers.CharField(max_length=50, required=False)
    superintendent_name = serializers.CharField(max_length=150, required=False)
    superintendent_ppb_no = serializers.CharField(max_length=50, required=False)
    mpesa_shortcode = serializers.CharField(max_length=20, required=False)
    shortcode_type = serializers.ChoiceField(choices=['PAYBILL', 'TILL'], required=False, default='PAYBILL')
    indemnity_signed = serializers.BooleanField(required=False, default=False)

    def validate_phone_number(self, value):
        normalized = normalize_kenyan_phone(value)
        if User.objects.filter(phone_number=normalized).exists() or User.objects.filter(username=normalized).exists():
            raise serializers.ValidationError('Phone number already registered.')
        return normalized

    def validate(self, attrs):
        if attrs['role'] == 'PHARMACY':
            required = ['pharmacy_name', 'estate', 'ppb_premises_no', 'superintendent_name', 'superintendent_ppb_no', 'mpesa_shortcode']
            missing = [f for f in required if not attrs.get(f)]
            if missing:
                raise serializers.ValidationError(f"Pharmacy registration requires: {', '.join(missing)}")
            if not attrs.get('indemnity_signed'):
                raise serializers.ValidationError('You must accept the Cap 244 Compliance & Indemnity Declaration.')
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        role = validated_data['role']
        phone = validated_data['phone_number']
        default_name = (
            validated_data.get('superintendent_name') or validated_data.get('pharmacy_name')
            if role == 'PHARMACY'
            else phone
        )
        user = User(
            username=phone,
            phone_number=phone,
            display_name=validated_data.get('display_name') or default_name,
            role=role,
        )
        user.set_password(validated_data['password'])
        user.save()

        if role == 'PHARMACY':
            county_key = validated_data['estate'].strip().lower()
            default_lat, default_lng = COUNTY_COORDS.get(county_key, (-1.218500, 36.889200))
            Pharmacy.objects.create(
                owner=user,
                name=validated_data['pharmacy_name'],
                estate=validated_data['estate'],
                ward=validated_data.get('ward', ''),
                address=validated_data.get('address') or validated_data['estate'],
                latitude=validated_data.get('latitude', default_lat),
                longitude=validated_data.get('longitude', default_lng),
                phone_number=phone,
                ppb_premises_no=validated_data['ppb_premises_no'],
                superintendent_name=validated_data['superintendent_name'],
                superintendent_ppb_no=validated_data['superintendent_ppb_no'],
                mpesa_shortcode=validated_data['mpesa_shortcode'],
                shortcode_type=validated_data.get('shortcode_type', 'PAYBILL'),
                mpesa_account_name=validated_data['pharmacy_name'],
                indemnity_signed=True,
                is_verified=False,
            )
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        raw_username = (attrs.get('username') or '').strip()
        digits = ''.join(ch for ch in raw_username if ch.isdigit())
        if (digits.startswith('0') and len(digits) == 10) or (digits.startswith('254') and len(digits) == 12):
            phone_254 = '254' + digits[1:] if digits.startswith('0') else digits
            phone_07 = '0' + phone_254[3:]
            user = (
                User.objects.filter(username=phone_254).first()
                or User.objects.filter(phone_number=phone_254).first()
                or User.objects.filter(username=phone_07).first()
                or User.objects.filter(phone_number=phone_07).first()
            )
            if user:
                attrs['username'] = user.username
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data

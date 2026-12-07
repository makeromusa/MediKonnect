import secrets
import string
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from .models import User
from .serializers import (
    CustomTokenObtainPairSerializer,
    RegisterSerializer,
    UserSerializer,
    normalize_kenyan_phone,
)


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class PasswordResetView(APIView):
    """Reset password by verifying phone_number + display_name (Patient) or ppb_premises_no (Pharmacy)."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_phone = (request.data.get('phone_number') or '').strip()
        new_password = request.data.get('new_password') or ''
        display_name = (request.data.get('display_name') or '').strip()
        ppb_premises_no = (request.data.get('ppb_premises_no') or '').strip()

        if not raw_phone or not new_password:
            return Response(
                {'detail': 'Phone number and new password are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        phone = normalize_kenyan_phone(raw_phone)
        phone_07 = '0' + phone[3:] if phone.startswith('254') else phone
        user = (
            User.objects.filter(phone_number=phone).first()
            or User.objects.filter(username=phone).first()
            or User.objects.filter(phone_number=phone_07).first()
            or User.objects.filter(username=phone_07).first()
        )
        if not user:
            return Response({'detail': 'No account found for that phone number.'}, status=status.HTTP_404_NOT_FOUND)

        if user.role == 'PHARMACY':
            if not hasattr(user, 'pharmacy') or user.pharmacy.ppb_premises_no.strip().lower() != ppb_premises_no.lower():
                return Response(
                    {'detail': 'PPB Premises License No. does not match this pharmacy account.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            if not display_name or user.display_name.strip().lower() != display_name.lower():
                return Response(
                    {'detail': 'Display name does not match this account.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            validate_password(new_password, user)
        except DjangoValidationError as exc:
            return Response({'detail': ' '.join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save(update_fields=['password'])
        return Response({'detail': 'Password reset successful. You may now sign in.'})


class PasswordSuggestionView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        upper = string.ascii_uppercase
        lower = string.ascii_lowercase
        digits = string.digits
        symbols = '@#$%*!'
        all_chars = upper + lower + digits + symbols
        suggestions = []
        for _ in range(3):
            chars = [
                secrets.choice(upper),
                secrets.choice(lower),
                secrets.choice(digits),
                secrets.choice(symbols),
                *[secrets.choice(all_chars) for _ in range(8)],
            ]
            secrets.SystemRandom().shuffle(chars)
            suggestions.append(''.join(chars))
        return Response({'suggestions': suggestions})

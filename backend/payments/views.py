import logging
import random
import uuid
from django.conf import settings
from django.db import IntegrityError, transaction
from django_daraja.mpesa.core import MpesaClient
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import IsPatient, IsVerifiedPharmacy
from accounts.serializers import normalize_kenyan_phone
from orders.models import Reservation, release_expired_holds, release_reservation_stock
from .models import PaymentTransaction

CALLBACK_STATUS_MAP = {
    1032: 'CANCELLED',
    1037: 'TIMEOUT',
}


logger = logging.getLogger(__name__)


class PaymentTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentTransaction
        fields = [
            'id', 'reservation', 'channel', 'checkout_request_id',
            'mpesa_receipt_number', 'phone_number', 'amount_kes',
            'result_code', 'result_desc', 'status', 'created_at',
        ]


def confirm_reservation_payment(reservation_id: int):
    with transaction.atomic():
        res = Reservation.objects.select_for_update().get(pk=reservation_id)
        if res.status == 'CONFIRMED':
            return res
        pin = f"{random.randint(1000, 9999)}"
        res.set_pickup_pin(pin)
        res.status = 'CONFIRMED'
        res.expires_at = None  # Unlimited pickup window once confirmed
        res.save(update_fields=['status', 'pickup_pin_hash', 'pickup_pin_display', 'expires_at', 'updated_at'])
        return res


class STKPushView(APIView):
    permission_classes = [IsPatient]

    def post(self, request):
        release_expired_holds()
        res_id = request.data.get('reservation_id')
        phone = normalize_kenyan_phone(request.data.get('phone_number', request.user.phone_number))

        res = Reservation.objects.select_related('pharmacy').filter(pk=res_id, patient=request.user).first()
        if not res:
            return Response({'detail': 'Reservation not found.'}, status=status.HTTP_404_NOT_FOUND)
        if res.status != 'PENDING_PAYMENT':
            return Response({'detail': f'Reservation is {res.status}; payment locked or completed.'}, status=status.HTTP_400_BAD_REQUEST)

        active = PaymentTransaction.objects.filter(reservation=res, channel='STK_PUSH', status='PENDING').first()
        if active:
            return Response(PaymentTransactionSerializer(active).data, status=status.HTTP_200_OK)

        amount = max(1, int(round(res.total_amount_kes)))
        try:
            cl = MpesaClient()
            resp = cl.stk_push(
                phone,
                amount,
                res.reference_code,
                f"MediKonnect {res.reference_code}",
                settings.MPESA_CALLBACK_URL,
            )
            resp_json = resp.json() if hasattr(resp, 'json') else {}
        except Exception:
            logger.exception('M-Pesa STK Push failed for reservation %s', res.reference_code)
            return Response(
                {'detail': 'Could not start M-Pesa payment. Please try again or use Paybill/Till.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        checkout_id = resp_json.get('CheckoutRequestID') if isinstance(resp_json, dict) else None
        response_code = resp_json.get('ResponseCode') if isinstance(resp_json, dict) else None
        if not checkout_id or str(response_code) != '0':
            logger.warning(
                'M-Pesa STK Push returned no valid checkout for reservation %s',
                res.reference_code,
            )
            return Response(
                {'detail': 'M-Pesa did not accept the payment request. Please try again or use Paybill/Till.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        tx = PaymentTransaction.objects.create(
            reservation=res,
            channel='STK_PUSH',
            checkout_request_id=checkout_id,
            phone_number=phone,
            amount_kes=res.total_amount_kes,
            status='PENDING',
            result_desc=str(resp_json.get('CustomerMessage', 'STK Push sent'))[:255],
        )
        return Response(PaymentTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)


class MpesaCallbackView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        stk = request.data.get('Body', {}).get('stkCallback', {})
        checkout_id = stk.get('CheckoutRequestID') or request.data.get('checkout_request_id')
        result_code = stk.get('ResultCode', request.data.get('result_code'))
        result_desc = stk.get('ResultDesc', request.data.get('result_desc', ''))

        if not checkout_id:
            return Response({'detail': 'Missing CheckoutRequestID'}, status=status.HTTP_400_BAD_REQUEST)

        tx = PaymentTransaction.objects.filter(checkout_request_id=checkout_id).first()
        if not tx:
            return Response({'detail': 'Transaction not found'}, status=status.HTTP_404_NOT_FOUND)
        if tx.status == 'SUCCESS':
            return Response({'status': 'already_processed'})

        receipt = request.data.get('mpesa_receipt_number', '')
        for item in stk.get('CallbackMetadata', {}).get('Item', []):
            if item.get('Name') == 'MpesaReceiptNumber':
                receipt = str(item.get('Value', ''))

        tx.result_code = int(result_code) if result_code is not None else None
        tx.result_desc = str(result_desc)[:255]
        tx.raw_payload = request.data

        if tx.result_code == 0:
            tx.status = 'SUCCESS'
            tx.mpesa_receipt_number = receipt or f"MK{uuid.uuid4().hex[:8].upper()}"
            tx.save()
            confirm_reservation_payment(tx.reservation_id)
        else:
            tx.status = CALLBACK_STATUS_MAP.get(tx.result_code, 'FAILED')
            tx.save()

        return Response({'status': tx.status, 'reservation_id': tx.reservation_id})


class ManualTransIDView(APIView):
    permission_classes = [IsPatient]

    def post(self, request):
        res_id = request.data.get('reservation_id')
        trans_id = str(request.data.get('mpesa_receipt_number', '')).strip().upper()
        if len(trans_id) < 8:
            return Response({'detail': 'Enter a valid M-Pesa TransID (e.g. QK84H72X1P).'}, status=status.HTTP_400_BAD_REQUEST)

        res = Reservation.objects.filter(pk=res_id, patient=request.user).first()
        if not res:
            return Response({'detail': 'Reservation not found.'}, status=status.HTTP_404_NOT_FOUND)
        if res.status not in ('PENDING_PAYMENT', 'MANUAL_REVIEW'):
            return Response({'detail': f'Cannot submit TransID in {res.status} state.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            tx = PaymentTransaction.objects.create(
                reservation=res,
                channel='MANUAL_TRANS_ID',
                mpesa_receipt_number=trans_id,
                phone_number=request.user.phone_number,
                amount_kes=res.total_amount_kes,
                status='MANUAL_REVIEW',
                result_desc='Submitted by patient for Paybill/Till verification',
            )
        except IntegrityError:
            return Response({'detail': 'This M-Pesa TransID has already been used.'}, status=status.HTTP_409_CONFLICT)

        res.status = 'MANUAL_REVIEW'
        res.save(update_fields=['status', 'updated_at'])
        return Response(PaymentTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)


class VerifyManualTransIDView(APIView):
    permission_classes = [IsVerifiedPharmacy]

    def post(self, request, pk):
        tx = PaymentTransaction.objects.select_related('reservation').filter(
            pk=pk, reservation__pharmacy=request.user.pharmacy, status='MANUAL_REVIEW'
        ).first()
        if not tx:
            return Response({'detail': 'Pending manual transaction not found.'}, status=status.HTTP_404_NOT_FOUND)

        approved = str(request.data.get('approved', 'true')).lower() in ('true', '1', 'yes')
        if approved:
            tx.status = 'SUCCESS'
            tx.result_code = 0
            tx.result_desc = 'Verified by Pharmacy Superintendent'
            tx.save()
            confirm_reservation_payment(tx.reservation_id)
        else:
            with transaction.atomic():
                tx.status = 'FAILED'
                tx.result_desc = 'TransID not found on Paybill/Till statement'
                tx.save()
                release_reservation_stock(tx.reservation)
                tx.reservation.status = 'CANCELLED'
                tx.reservation.save(update_fields=['status', 'updated_at'])

        return Response(PaymentTransactionSerializer(tx).data)


class PharmacyManualQueueView(APIView):
    permission_classes = [IsVerifiedPharmacy]

    def get(self, request):
        txs = PaymentTransaction.objects.select_related('reservation').filter(
            reservation__pharmacy=request.user.pharmacy,
            status='MANUAL_REVIEW',
        ).order_by('-created_at')
        data = [
            {
                **PaymentTransactionSerializer(tx).data,
                'reference_code': tx.reservation.reference_code,
            }
            for tx in txs
        ]
        return Response(data)

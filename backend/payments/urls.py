from django.urls import path
from .views import (
    ManualTransIDView,
    MpesaCallbackView,
    PharmacyManualQueueView,
    STKPushView,
    VerifyManualTransIDView,
)

urlpatterns = [
    path('stk-push/', STKPushView.as_view(), name='mpesa-stk-push'),
    path('mpesa/callback/', MpesaCallbackView.as_view(), name='mpesa-callback'),
    path('manual-transid/', ManualTransIDView.as_view(), name='mpesa-manual-transid'),
    path('manual-queue/', PharmacyManualQueueView.as_view(), name='mpesa-manual-queue'),
    path('<int:pk>/verify-manual/', VerifyManualTransIDView.as_view(), name='mpesa-verify-manual'),
]

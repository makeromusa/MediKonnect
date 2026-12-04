from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    CountyListView,
    MedicineCatalogListView,
    MedicineSearchView,
    PharmacyInventoryViewSet,
    PharmacyStatsView,
    ReviewViewSet,
)

router = DefaultRouter()
router.register(r'pharmacy/inventory', PharmacyInventoryViewSet, basename='pharmacy-inventory')
router.register(r'reviews', ReviewViewSet, basename='review')

urlpatterns = [
    path('medicines/counties/', CountyListView.as_view(), name='medicine-counties'),
    path('medicines/catalog/', MedicineCatalogListView.as_view(), name='medicine-catalog'),
    path('medicines/search/', MedicineSearchView.as_view(), name='medicine-search'),
    path('pharmacy/stats/', PharmacyStatsView.as_view(), name='pharmacy-stats'),
    path('', include(router.urls)),
]

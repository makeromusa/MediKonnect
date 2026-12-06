import os
from datetime import timedelta
from pathlib import Path
import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')

SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
DEBUG = os.getenv('DEBUG', 'True') == 'True'
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1,testserver').split(',')
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        'CSRF_TRUSTED_ORIGINS',
        'https://medikonnect-api-gvgebfa0dgc2fkf7.uaenorth-01.azurewebsites.net,https://medi-konnect-six.vercel.app',
    ).split(',')
    if o.strip()
]

INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'rest_framework',
    'rest_framework_simplejwt',
    'django_filters',
    'drf_spectacular',
    'django_daraja',
    'accounts',
    'pharmacy',
    'orders',
    'payments',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Nairobi'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

CORS_ALLOWED_ORIGINS = [
    o.strip() for o in os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173').split(',') if o.strip()
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=4),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'MediKonnect API',
    'DESCRIPTION': 'Regulated Community Pharmacy Discovery, Price Transparency & Reserved Pickup Platform (Kenya)',
    'VERSION': '3.0.0',
}

JAZZMIN_SETTINGS = {
    'site_title': 'MediKonnect Admin',
    'site_header': 'MediKonnect',
    'site_brand': 'MediKonnect Admin',
    'welcome_sign': 'MediKonnect PPB & Compliance Console',
    'copyright': 'Designed by Asman Musa',
    'show_ui_builder': False,
    'navigation_expanded': True,
    'related_modal_active': True,
    'order_with_respect_to': ['pharmacy', 'orders', 'payments', 'accounts'],
    'custom_css': 'admin/css/mk_admin.css',
    'custom_js': 'admin/js/mk_admin.js',
    'topmenu_links': [
        {'name': 'Pending Pharmacy Requests', 'url': 'admin:pharmacy_pendingpharmacy_changelist'},
        {'name': 'Verified Pharmacies', 'url': 'admin:pharmacy_pharmacy_changelist'},
    ],
    'icons': {
        'accounts.PatientUser': 'fas fa-user-injured',
        'accounts.PharmacyAccountUser': 'fas fa-user-md',
        'accounts.PlatformAdminUser': 'fas fa-user-shield',
        'pharmacy.PendingPharmacy': 'fas fa-hourglass-half',
        'pharmacy.Pharmacy': 'fas fa-clinic-medical',
        'pharmacy.GenericMolecule': 'fas fa-flask',
        'pharmacy.Medicine': 'fas fa-pills',
        'pharmacy.InventoryItem': 'fas fa-boxes',
        'pharmacy.PPBAuditLog': 'fas fa-shield-alt',
        'pharmacy.Review': 'fas fa-star',
        'orders.Reservation': 'fas fa-clipboard-check',
        'orders.PrescriptionRecord': 'fas fa-file-medical',
        'payments.PaymentTransaction': 'fas fa-money-check-alt',
    },
}

JAZZMIN_UI_TWEAKS = {
    'theme': 'flatly',
    'navbar': 'navbar-white navbar-light',
    'sidebar': 'sidebar-dark-primary',
    'accent': 'accent-teal',
    'brand_colour': 'navbar-navy',
}

# M-Pesa Daraja Configuration (from .env)
MPESA_ENVIRONMENT = os.getenv('MPESA_ENVIRONMENT', 'sandbox')
MPESA_CONSUMER_KEY = os.getenv('MPESA_CONSUMER_KEY', '')
MPESA_CONSUMER_SECRET = os.getenv('MPESA_CONSUMER_SECRET', '')
MPESA_SHORTCODE = os.getenv('MPESA_SHORTCODE', '174379')
MPESA_EXPRESS_SHORTCODE = os.getenv('MPESA_EXPRESS_SHORTCODE', '174379')
MPESA_SHORTCODE_TYPE = os.getenv('MPESA_SHORTCODE_TYPE', 'paybill')
MPESA_PASSKEY = os.getenv('MPESA_PASSKEY', '')
MPESA_CALLBACK_URL = os.getenv('MPESA_CALLBACK_URL', 'https://example.com/api/payments/mpesa/callback/')

# Supabase Private Storage (ODPC DPA 2019)
SUPABASE_URL = os.getenv('SUPABASE_URL', '')
SUPABASE_SECRET_KEY = os.getenv('SUPABASE_SECRET_KEY', '')
SUPABASE_RX_BUCKET = os.getenv('SUPABASE_RX_BUCKET', 'rx-prescriptions')

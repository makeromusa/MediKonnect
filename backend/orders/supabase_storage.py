import requests
from django.conf import settings


def _headers():
    return {
        'apikey': settings.SUPABASE_SECRET_KEY,
        'Authorization': f'Bearer {settings.SUPABASE_SECRET_KEY}',
    }


def upload_rx_to_supabase(file_obj, object_path: str) -> str | None:
    """Upload Rx file to private Supabase Storage bucket via HTTPS (443)."""
    if not settings.SUPABASE_URL or not settings.SUPABASE_SECRET_KEY:
        return None
    url = f"{settings.SUPABASE_URL}/storage/v1/object/{settings.SUPABASE_RX_BUCKET}/{object_path}"
    file_obj.seek(0)
    headers = {
        **_headers(),
        'Content-Type': getattr(file_obj, 'content_type', 'image/jpeg') or 'image/jpeg',
        'x-upsert': 'true',
    }
    resp = requests.post(url, headers=headers, data=file_obj.read(), timeout=15)
    file_obj.seek(0)
    if resp.status_code in (200, 201):
        return object_path
    return None


def get_rx_signed_url(object_path: str, expires_in: int = 600) -> str | None:
    """Generate a 10-minute (600s) view-only signed URL from private Supabase Storage."""
    if not object_path or not settings.SUPABASE_URL or not settings.SUPABASE_SECRET_KEY:
        return None
    url = f"{settings.SUPABASE_URL}/storage/v1/object/sign/{settings.SUPABASE_RX_BUCKET}/{object_path}"
    resp = requests.post(url, headers={**_headers(), 'Content-Type': 'application/json'}, json={'expiresIn': expires_in}, timeout=10)
    if resp.status_code == 200:
        signed = resp.json().get('signedURL', '')
        if signed.startswith('/'):
            return f"{settings.SUPABASE_URL}/storage/v1{signed}"
        return signed
    return None

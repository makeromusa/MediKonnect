# MediKonnect Kenya

**Regulated Community Pharmacy Discovery, Price Transparency & Reserved Counter-Pickup Platform**

MediKonnect connects patients across all 47 Kenyan counties with Pharmacy and Poisons Board (PPB) verified community pharmacies for transparent medicine pricing, atomic 12-minute stock holds, direct M-Pesa settlement, and verified counter pickup using a 4-digit Pickup PIN.

* **Live Patient & Pharmacy Web App (Vercel):** https://medi-konnect-six.vercel.app/
* **Live Backend API & Swagger Docs (Azure):** https://medikonnect-api-gvgebfa0dgc2fkf7.uaenorth-01.azurewebsites.net/api/docs/
* **PPB & Platform Admin Console (Azure):** https://medikonnect-api-gvgebfa0dgc2fkf7.uaenorth-01.azurewebsites.net/admin/

---

## Problem & Regulatory Design

Patients in Kenya frequently travel between multiple chemists without knowing real-time stock availability, unit pricing, or whether a premises holds an active PPB license. At the same time, unregulated online medicine delivery and escrow wallets violate Kenyan pharmacy, payment, and health-data regulations.

MediKonnect is engineered around four statutory guardrails:

| Regulation | Requirement | Code-Level Enforcement |
| :--- | :--- | :--- |
| **PPB Cap 244 & Cap 245** | Only licensed pharmacies may list stock; no POM ads or automated drug substitution. | New pharmacies default to `is_verified=False` and remain hidden from search and blocked (`403`) from inventory writes until an Admin completes a 4-check review logged to `PPBAuditLog`. Search is pull-only (`q >= 3` chars). Controlled narcotics (`CONTROLLED_BLOCKED`) are excluded from search and inventory creation. |
| **ODPC Data Protection Act 2019** | Health-data minimization, encrypted storage, and strict access control. | Patient registration collects only `phone_number`, `display_name`, and `password`. Prescription photos are compressed client-side, hashed (`rx_sha256`), uploaded to a private Supabase Storage bucket (`rx-prescriptions`), and served via 600-second signed URLs. Platform Admins are strictly blocked (`403` on `/rx-url/` and `exclude=('rx_image',)` in Django Admin). |
| **CBK Payment Service Provider Rules** | No unlicensed escrow or wallet custody. | MediKonnect holds zero patient funds. M-Pesa STK Push and manual Paybill/Till payments settle directly to the dispensing pharmacy's `mpesa_shortcode`. |
| **KRA eTIMS** | Point-of-sale tax attribution at the dispensing pharmacy. | The dispensing pharmacy captures its official KRA eTIMS receipt number (`etims_receipt_no`) during counter handover alongside the 4-digit Pickup PIN. |

---

## System Architecture

```text
+-----------------------------------+       HTTPS / JWT        +----------------------------------------+
|  React 19 + Vite + Bootstrap 5    | -----------------------> |  Django 6 + DRF (Azure App Service)    |
|  (Vercel)                         |                          |                                        |
|  - Patient Storefront (/, /orders)|                          |  - accounts  (JWT, 07/2547, roles)     |
|  - Pharmacy Portal (/pharmacy)    |                          |  - pharmacy  (47 counties, GPS, PPB)   |
|  - Canvas Rx Image Compression    |                          |  - orders    (select_for_update locks) |
|  - React-Leaflet / OpenMap        |                          |  - payments  (Daraja STK & TransID)    |
+-----------------------------------+                          +----+------------------+----------------+
                                                                    |                  |
                                                    PostgreSQL SSL  |                  | HTTPS Signed URLs
                                                                    v                  v
                                                          +------------------+   +----------------------+
                                                          | Supabase DB      |   | Supabase Storage     |
                                                          | (Session Pooler) |   | (rx-prescriptions)   |
                                                          +------------------+   +----------------------+
```

### Three Role-Isolated Interfaces

1. **Patient Storefront & Orders (`/`, `/auth`, `/orders`)**
   * Pull-only medicine and generic molecule search across all 47 Kenyan counties (`backend/pharmacy/counties.py`).
   * Automatic browser GPS Haversine distance sorting (`km away`) when location permission is granted, paired with an interactive OpenStreetMap view.
   * Single-pharmacy checkout (max 5 packs per item), operating-hours gate (`is_open_now()`), client-side Canvas prescription compression (`frontend/src/utils/compressImage.js`), live `12:00` countdown timer, M-Pesa STK Push + manual `TransID` fallback, and unified `07XX` / `2547XX` login & password reset.
2. **Pharmacy Operations Portal (`/pharmacy/login`, `/pharmacy`)**
   * Dedicated onboarding flow with 47-county selection, GPS coordinate capture, and a pending-verification gate for unapproved pharmacies.
   * Displays the superintendent pharmacist's name in the account bar and pharmacy details in the portal header.
   * Real-time inventory management (Add from PPB Catalog, Add New Medicine with automatic `OTC`/`POM`/`CONTROLLED_BLOCKED` classification, Edit price/stock, Delete, `-1 Walk-In`, Out-of-Stock toggle, 1-tap accuracy heartbeat).
   * Prescription review queue (600-second private signed URLs + rejection reason capture), manual `TransID` verification queue, and counter dispense (4-digit Pickup PIN + physical paper Rx check + KRA eTIMS receipt).
3. **PPB & Platform Governance Console (`/admin/`)**
   * Styled with `django-jazzmin` (Bootswatch Flatly) and custom MediKonnect templates (`backend/templates/admin/`).
   * Live executive KPI cards (Pending Requests, Verified Pharmacies, Active Reservations, Registered Patients) and clean audit action timeline.
   * Role-separated `PatientUser`, `PharmacyAccountUser`, and `PlatformAdminUser` proxy models with Edit and Delete bulk actions.
   * Dedicated `PendingPharmacy` queue (`backend/templates/admin/pharmacy/review_application.html`) enforcing a 4-point Human-in-the-Loop verification checklist before publishing a pharmacy live.

---

## Key Engineering Highlights

* **Concurrency & Double-Booking Prevention (`backend/orders/services.py`, `backend/orders/models.py`):** Stock checks and deductions run inside `@transaction.atomic` with `InventoryItem.objects.select_for_update()`. Unpaid `PENDING_PAYMENT` holds expire after 12 minutes and are automatically returned to `available_quantity` by `release_expired_holds()`. Confirmed orders clear `expires_at` (`None`) so paid patients have an unlimited pickup window.
* **Anti-Griefing Guard (`backend/orders/views.py`):** Patients with 3 or more expired holds within 24 hours are rate-limited (`429`) from locking additional inventory.
* **OTC vs. POM Enforcement (`backend/pharmacy/models.py`):** `classify_schedule_class()` prevents controlled narcotics from being listed and forces prescription molecules (`Amoxicillin`, `Azithromycin`, `Metformin`, `Losartan`, `Insulin`, etc.) to `POM` even if submitted as `OTC`.
* **Payment Replay Protection (`backend/payments/models.py`, `backend/payments/views.py`):** Unique database constraints on `checkout_request_id` and `mpesa_receipt_number` block duplicate `TransID` submissions (`409 Conflict`). Rejected manual transactions automatically release locked inventory via `release_reservation_stock()`.
* **Code Splitting & Request Cancellation (`frontend/src/App.jsx`, `frontend/src/pages/MedicineSearchPage.jsx`):** Route-level `React.lazy` + `Suspense` splitting and `AbortController` search debouncing prevent stale network responses.

---

## Project Structure

```text
MediKonnect/
├── .github/workflows/
│   └── azure-backend-deploy.yml   # CI: manage.py check, manage.py test, Azure deploy
├── backend/
│   ├── accounts/                  # Custom User, role proxies, JWT 07/2547 login, password reset
│   ├── config/                    # Django settings, Jazzmin config, URL routing, Swagger
│   ├── orders/                    # Reservations, atomic stock services, Supabase Rx storage, tests
│   ├── payments/                  # Safaricom Daraja STK Push, webhook callback, manual TransID
│   ├── pharmacy/                  # 47 counties, PPB models, search/inventory APIs, admin review
│   ├── static/admin/              # Custom Django Admin CSS & JS
│   └── templates/admin/           # Custom KPI dashboard & Human-in-the-Loop PPB review view
└── frontend/
    ├── public/favicon.svg
    └── src/
        ├── components/            # Topbar, Sidebar, Footer, CountdownTimer, PasswordField, StatCard
        ├── context/AuthContext.jsx
        ├── pages/                 # MedicineSearchPage, AuthPage, PatientOrdersPage, PharmacyAuthPage, PharmacyPortalPage
        └── utils/compressImage.js # Browser Canvas Rx image compression
```

---

## Core API Endpoints

| Area | Endpoint | Purpose |
| :--- | :--- | :--- |
| **Auth** | `POST /api/auth/register/`, `POST /api/auth/login/` | Role-scoped registration and normalized `07XX`/`2547XX` JWT login |
| **Password** | `GET /api/auth/password-suggestions/`, `POST /api/auth/password-reset/` | Strong password generator and account-verified password reset |
| **Discovery** | `GET /api/medicines/search/?q=&estate=&lat=&lng=` | Pull-only search (`q >= 3`), county filter, and Haversine GPS sorting |
| **Metadata** | `GET /api/medicines/counties/`, `GET /api/medicines/catalog/` | 47 Kenyan counties list and PPB-classified medicine catalog |
| **Inventory** | `CRUD /api/pharmacy/inventory/`, `POST .../confirm-accurate/` | Verified pharmacy stock management and 1-tap freshness heartbeat |
| **Orders** | `POST /api/reservations/`, `POST .../review-rx/`, `POST .../dispense/` | Atomic 12m stock lock, POM Rx gate, and Pickup PIN + eTIMS dispense |
| **Rx Privacy** | `GET /api/reservations/{id}/rx-url/` | 600-second private signed URL (Patient/Pharmacy only; Admin blocked) |
| **Payments** | `POST /api/payments/stk-push/`, `POST /api/payments/mpesa/callback/` | Safaricom Daraja STK Push and payment webhook confirmation |

---

## Local Development Setup

### 1. Backend (`/backend`)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver 8000
```

### 2. Frontend (`/frontend`)

```bash
cd frontend
npm install
npm run dev
```

Optional `frontend/.env` for local backend:
```env
VITE_API_URL=http://127.0.0.1:8000/api
```

---

## Automated Tests & CI/CD

```bash
cd backend
python manage.py check
python manage.py test
```

The test suite (`backend/orders/tests.py` and `backend/payments/tests.py`) verifies:
* Pull-only search (`q < 3`), `CONTROLLED_BLOCKED` exclusion, unverified pharmacy exclusion, and GPS `distance_km` calculation.
* End-to-end pharmacist registration, PPB Admin verification gate, automatic `OTC` vs. `POM` classification, and narcotic blocking.
* 5-pack reservation limit, atomic stock locking, M-Pesa STK Push error handling, callback confirmation, 4-digit Pickup PIN generation, and counter dispense.
* ODPC DPA 2019 enforcement (Platform Admin blocked `403` from `/rx-url/`).
* `07XX` / `2547XX` password reset and strong password suggestions.

Every push to `main` touching `backend/**` runs `python manage.py check` and `python manage.py test` in GitHub Actions before deploying to Azure App Service.

---

**Author:** Asman Makero Musa

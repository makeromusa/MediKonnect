# MediKonnect Kenya

**Regulated Community Pharmacy Discovery, Price Transparency & Reserved Pickup Platform**

MediKonnect connects patients in Kenya with Pharmacy and Poisons Board (PPB) verified community pharmacies for transparent medicine pricing, atomic 12-minute stock holds, direct M-Pesa settlement, and counter pickup with a 4-digit Pickup PIN.

---

## Regulatory & Compliance Architecture

| Domain | Regulation | Enforcement in MediKonnect |
| :--- | :--- | :--- |
| **Pharmacy Licensing** | PPB Cap 244 & Cap 245 | Pharmacies register with `is_verified=False` and remain hidden from public search and blocked from inventory actions until a Platform Admin verifies PPB premises, superintendent license, GPS coordinates, and M-Pesa shortcode (`PPBAuditLog`). |
| **Schedule Classification** | PPB Schedule Rules | **OTC** medicines lock immediately (`PENDING_PAYMENT`). **POM** (Prescription-Only) medicines enforce pre-payment Rx upload (`PENDING_RX`) and pharmacist approval before payment, plus physical paper Rx sighting at counter dispense. **Controlled narcotics/psychotropics** (`CONTROLLED_BLOCKED`) are strictly excluded. |
| **Search & Advertising** | PPB Cap 244 | Pull-only search (`q >= 3` characters). Zero unsolicited POM promotions and zero automated drug substitution/recommendation engines. |
| **Data Privacy** | ODPC Data Protection Act 2019 | Patient onboarding collects minimal PII (`phone_number`, `display_name`). Prescription photos are compressed client-side, stored in a private Supabase Storage bucket (`rx-prescriptions`), accessed via 600-second signed URLs, and strictly excluded from Django Admin (`exclude = ('rx_image',)`). |
| **Payments & Tax** | CBK PSP & KRA eTIMS | **Zero escrow:** MediKonnect holds no funds. M-Pesa STK Push and Paybill/Till payments settle directly to the dispensing pharmacy's `mpesa_shortcode`. Official KRA eTIMS receipt numbers are recorded at counter handover. |

---

## System Architecture (Three Distinct Portals)

1. **Patient Storefront & Orders (`/`, `/auth`, `/orders`)** — React 19 + Vite + Bootstrap 5 + OpenMap
   - Pull-only medicine/molecule search across all 47 Kenyan counties with automatic browser GPS (`Near Me`) Haversine distance sorting (`km away`) when location permission is granted.
   - Single-pharmacy checkout (max 5 packs/item), operating-hours gate, client-side Rx image compression, live `12:00` countdown timer, M-Pesa STK Push + manual `TransID` fallback, 4-digit Pickup PIN, and unified `07XX`/`2547XX` login & password reset with strength suggestions.
2. **Pharmacy Operations Portal (`/pharmacy/login`, `/pharmacy`)** — React 19 + Vite
   - Isolated login & PPB onboarding route with 47-county selection and GPS capture; unverified accounts see a pending-verification gate.
   - Displays superintendent pharmacist name in the account bar and pharmacy PPB details in the portal header.
   - 1-tap stock accuracy heartbeat, `-1 Walk-In` counter decrement, Out-of-Stock toggle, in-portal **Add Medicine**, **Edit** & **Delete** inventory, Rx review queue with rejection reasons, manual `TransID` verification queue, and PIN + KRA eTIMS counter dispense.
3. **PPB & Platform Governance Console (`/admin/`)** — Django Admin (`django-jazzmin`)
   - Executive KPI cards (Pending Requests, Verified Pharmacies, Active Reservations, Registered Patients) and clean audit timeline.
   - Role-separated **Patients**, **Pharmacy Accounts**, and **Platform Admins** with bulk **Edit** & **Delete** actions.
   - Dedicated **Pharmacy Verification Requests** queue requiring a 4-check Human-in-the-Loop PPB review before publishing live (`PPBAuditLog`), plus immutable `PaymentTransaction` audit logs and metadata-only `PrescriptionRecord` oversight.

---

## Core Business Rules

1. **OTC vs. POM Determination:**
   - Controlled narcotics (`Morphine`, `Codeine`, `Tramadol`, `Pethidine`, `Diazepam`, etc.) are classified `CONTROLLED_BLOCKED` and rejected from search and inventory creation.
   - Prescription-only molecules (`Amoxicillin`, `Azithromycin`, `Ciprofloxacin`, `Metformin`, `Losartan`, `Omeprazole`, `Salbutamol`, etc.) are automatically enforced as `POM` (`requires_prescription = True`).
   - **OTC** orders transition straight to `PENDING_PAYMENT` with a 12-minute `select_for_update()` stock lock.
   - **POM** orders require Rx upload + ODPC consent (`PENDING_RX`) -> pharmacist approval -> `PENDING_PAYMENT` (12-minute lock) -> payment -> `CONFIRMED` -> counter `paper_rx_sighted` check before `DISPENSED`.
2. **Self-Healing Expiry & Unlimited Confirmed Collection:**
   - Unpaid `PENDING_PAYMENT` holds automatically return to `available_quantity` after 12 minutes via `release_expired_holds()`.
   - Once paid (`CONFIRMED`), `expires_at` is cleared (`None`) so the patient has an unlimited collection window using their 4-digit Pickup PIN.

---

## Tech Stack

- **Backend:** Python 3.12, Django 6, Django REST Framework, `djangorestframework-simplejwt`, `drf-spectacular` (`/api/docs/`), `django-daraja`, `django-jazzmin`, WhiteNoise, Gunicorn.
- **Database & Storage:** PostgreSQL (Supabase Session Pooler) & Supabase Private Storage (`rx-prescriptions`).
- **Frontend:** React 19, Vite, Bootstrap 5, Bootstrap Icons, React Router, Axios, React-Leaflet.
- **Hosting & CI/CD:** Azure App Service (Backend), Vercel (Frontend), GitHub Actions (`manage.py check` + `manage.py test` on push to `main`).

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

Configure `frontend/.env` if pointing to a custom backend:
```env
VITE_API_URL=http://127.0.0.1:8000/api
```

---

## Automated Tests

```bash
cd backend
python manage.py check
python manage.py test
```

The test suite verifies:
- PPB verification gate (unverified pharmacies blocked from search & inventory endpoints).
- Pull-only search (`q < 3` returns empty), `CONTROLLED_BLOCKED` exclusion, and GPS `distance_km` sorting.
- Automatic `OTC` vs. `POM` schedule enforcement.
- Real pharmacist registration -> human-in-the-loop admin verification -> adding medicine -> OTC & POM end-to-end reservation, M-Pesa callback, Pickup PIN, and dispense.
- ODPC DPA 2019 enforcement (Admin blocked `403` from viewing prescription image URLs).
- Password reset and strong password suggestions.

---

**Author:** Asman Makero Musa

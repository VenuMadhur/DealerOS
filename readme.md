# DealerOS – Financial Disagreement Reconciliation Platform

DealerOS is a full-stack financial reconciliation platform built as part of the AdosX Developer Assessment. It compares transactions between two independent record-keeping systems (System A and System B), identifies discrepancies (value mismatches, duplicates, missing entries, orphans, date/location differences, and voided records), enforces strict backend multi-tenant isolation, and presents reconciliation metrics on a modern React dashboard.

---

## 1. Project Overview & Business Problem

In automotive dealership networks and financial operations, two distinct software systems record transaction events:
- **System A**: The primary operational transaction ledger (stores base value, adjustments, total settled amount, event date, dealership location, and status).
- **System B**: The secondary accounting or payment gateway ledger (stores recorded amounts, recorded dates, raw transaction reference numbers, and location).

While most transactions match identically, real-world data contains disagreements:
- **Dirty References**: Inconsistent casing (`rec1034`), extra whitespace (` REC - 1070 `), or bare numeric IDs (`1112`).
- **Dirty Formats**: Indian number formatting (`1,25,400.00`), blank strings, or missing values.
- **Split Transactions**: A single System A record settled via multiple System B payments.
- **Discrepancies**: Different amounts, missing records, unauthorized duplicates, date mismatches, cross-dealership location errors, and voided transactions.
- **Multi-Tenant Security**: Organizations (`ORG-A` and `ORG-B`) must only access their own records. If a transaction crosses organizational boundaries, external location IDs must remain masked (`[EXTERNAL_LOCATION]`).

DealerOS automates the ingestion, normalization, cross-system comparison, and interactive auditing of these transactions.

---

## 2. Technology Stack

- **Backend**: Python 3.11, Django 5.2, Django REST Framework 3.18
- **Database**: SQLite 3 (ACID compliant, zero-configuration local setup)
- **Frontend**: React 19, Vite 8, Axios 1.13
- **Styling**: Modern responsive CSS (custom color variables, CSS grid, flexbox, accessible badges)
- **Testing**: Pytest 8, pytest-django 4.14
- **Security & Multi-Tenancy**: Tenant-scoped ORM queries, bidirectional location masking, CORS headers

---

## 3. Project Structure

```
DealerOS/
├── datasets/                     # Authoritative CSV datasets (strictly untouched)
│   ├── locations.csv             # 5 Dealership locations (ORG-A & ORG-B)
│   ├── system_a.csv              # 120 System A primary records
│   └── system_b.csv              # 121 System B entry records
├── backend/                      # Django REST API & Comparison Engine
│   ├── config/                   # Django settings, WSGI, URLs, CORS configuration
│   ├── reconcile/                # Core reconciliation app
│   │   ├── management/commands/  # Atomic CSV importer (import_data.py)
│   │   ├── cleaning.py           # Reference & monetary value sanitizers
│   │   ├── compare.py            # Comparison engine (reconcile_for_org)
│   │   ├── models.py             # Location, SystemARecord, SystemBEntry models
│   │   ├── views.py              # DisagreementListView API endpoint
│   │   ├── urls.py               # API route definitions
│   │   └── tests.py              # 45 comprehensive automated tests
│   ├── manage.py
│   └── pytest.ini
├── frontend/                     # React Dashboard
│   ├── src/
│   │   ├── components/           # Header, FilterBar, SummaryCards, DisagreementTable
│   │   ├── services/api.js       # Axios client & fetchDisagreements with cancellation
│   │   ├── App.jsx               # Dashboard state controller & AbortController integration
│   │   ├── App.css               # Clean responsive styling & accessibility focus
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── DECISIONS.md                  # Architectural and business-rule rationale
├── README.md                     # Project documentation & setup instructions
├── requirements.txt              # Backend Python dependencies
└── .gitignore                    # Git ignore configuration
```

---

## 4. Step-by-Step Setup Instructions

Follow these exact steps to set up and run DealerOS locally. These commands have been verified in the local project workspace. (Verification from a fresh Git clone will be performed once the GitHub repository is configured in the subsequent stage.)

### Prerequisites
- Python 3.11+ installed (`python --version`)
- Node.js 18+ and npm installed (`node --version`, `npm --version`)
- Git installed (`git --version`)

---

### Step 1: Set Up Python Virtual Environment & Backend Dependencies

From the project root directory (`DealerOS`):

```bash
# 1. Create a virtual environment
python -m venv venv

# 2. Activate the virtual environment
# On Windows (Command Prompt / PowerShell):
venv\Scripts\activate
# On macOS / Linux:
source venv/bin/activate

# 3. Install backend dependencies
pip install -r requirements.txt
```

---

### Step 2: Apply Database Migrations & Import CSV Data

```bash
# 1. Navigate to the backend directory
cd backend

# 2. Apply database migrations to create SQLite schema
python manage.py migrate

# 3. Run the atomic data importer
python manage.py import_data
```

The importer reads `datasets/locations.csv`, `datasets/system_a.csv`, and `datasets/system_b.csv`. It executes within a single atomic transaction and reports:
- Total rows read and saved: `246 / 246` (Created: 246 on first run; Updated: 246 on subsequent runs; Skipped: 0).
- Normalizes dirty references and handles blank amounts safely without skipping any records.

---

### Step 3: Run Backend Automated Tests

Verify that all backend unit and API integration tests pass:

```bash
# Run the complete test suite
pytest
```
*Expected result: 45 passed in ~2.3 seconds.*

---

### Step 4: Start the Django Backend Server

```bash
# Start backend development server at http://127.0.0.1:8000
python manage.py runserver 8000
```

Keep this terminal window open.

---

### Step 5: Install Frontend Dependencies & Start React Dashboard

Open a **second terminal window** and navigate to the `frontend` folder:

```bash
# 1. Navigate to frontend directory
cd frontend

# 2. Install Node.js packages
npm install

# 3. Start the Vite development server
npm run dev
```

Open your browser and navigate to:
```
http://localhost:5173
```

> **Note on Development Server**: `npm run dev` starts a continuously running Vite development server with Hot Module Replacement (HMR). Keep this terminal active while interacting with the dashboard.

---

### Step 6: Build Frontend for Production (Optional)

To verify the production build of the React application:

> **Important**: Because `npm run dev` in Step 5 runs continuously in its terminal, either open a **third terminal window** to execute `npm run build`, or press `Ctrl + C` in the frontend terminal to stop the development server before running the build command.

```bash
cd frontend
npm run build
```
*Expected result: `vite build` completes with 0 errors and generates production-ready assets in `frontend/dist/`.*

---

## 5. API Endpoint Documentation

### Disagreements List Endpoint
`GET /api/disagreements/`

#### Query Parameters:
| Parameter | Type | Required | Allowed Values | Description |
| :--- | :--- | :---: | :--- | :--- |
| `org` | String | **Yes** | `ORG-A`, `ORG-B` | Tenant organization identifier. |
| `reason` | String | No | `VALUE_MISMATCH`, `DUPLICATE_IN_B`, `MISSING_IN_B`, `ORPHAN_IN_B`, `LOCATION_MISMATCH`, `DATE_MISMATCH`, `VOIDED_RECORD` | Filters the `results` list. Full summary totals remain preserved. |
| `sort` | String | No | `difference`, `-difference`, `a_value`, `-a_value`, `b_value`, `-b_value`, `record_id`, `-record_id`, `reason`, `-reason`, `location`, `-location`, `a_date`, `-a_date`, `b_date`, `-b_date` | Server-side sort field. Missing values (`null`) consistently sort last. |

#### Example 1: Fetch All Disagreements for ORG-A
**Request**:
```http
GET /api/disagreements/?org=ORG-A
```

**Response (`200 OK`)**:
```json
{
  "org_id": "ORG-A",
  "total_disagreements": 7,
  "summary": {
    "DATE_MISMATCH": 0,
    "DUPLICATE_IN_B": 1,
    "LOCATION_MISMATCH": 1,
    "MISSING_IN_B": 1,
    "ORPHAN_IN_B": 1,
    "VALUE_MISMATCH": 3,
    "VOIDED_RECORD": 0
  },
  "results": [
    {
      "record_id": "REC-1042",
      "reason": "DUPLICATE_IN_B",
      "location": "LOC-101",
      "a_value": "112837.06",
      "b_value": "225674.12",
      "difference": "112837.06",
      "details": "Multiple System B entries sum to 225674.12, which differs from System A total 112837.06",
      "a_date": "2026-02-17",
      "b_date": "2026-02-17",
      "b_entries": ["ENT/2026/4042", "ENT/2026/4902"]
    }
    // ... remaining records
  ]
}
```

#### Example 2: Reason Filter with Summary Preservation
**Request**:
```http
GET /api/disagreements/?org=ORG-A&reason=VALUE_MISMATCH
```
- `results`: Returns 3 records (`REC-1027`, `REC-1064`, `REC-1088`).
- `total_disagreements`: Preserved as `7`.
- `summary`: Preserved across all categories.

#### Example 3: Cross-Tenant Masking (`REC-1077`)
- In `ORG-A`: Returns `location: LOC-102`, and masks System B location as `[EXTERNAL_LOCATION]`.
- In `ORG-B`: Returns `location: LOC-201`, and masks System A location as `[EXTERNAL_LOCATION]`.
- Neither response leaks the opposing tenant's location ID.

---

## 6. Features Implemented

1. **Atomic Data Importer**:
   - `python manage.py import_data` wraps the entire CSV import in `transaction.atomic()`.
   - Normalizes references (`REC-1034`, `rec1034`, ` REC - 1070 `, `1112` $\rightarrow$ `REC-XXXX`).
   - Normalizes Indian monetary formatting (`1,25,400.00` $\rightarrow$ `Decimal("125400.00")`).
   - Treats blank values as `None` (database `NULL`), preserving missing amounts without converting to zero.
   - Fully idempotent (`update_or_create`).
2. **Comparison Engine (`reconcile/compare.py`)**:
   - Compares System A and System B using exact `Decimal` arithmetic.
   - Detects all 7 disagreement reasons: `VALUE_MISMATCH`, `DUPLICATE_IN_B`, `MISSING_IN_B`, `ORPHAN_IN_B`, `LOCATION_MISMATCH`, `DATE_MISMATCH`, and `VOIDED_RECORD`.
   - Accurately excludes valid split transactions (`REC-1055`: `71,950.93 + 107,926.39 = 179,877.32`).
   - Independent verification of dates and locations for every record.
   - Multi-tenant masking of external location IDs (`[EXTERNAL_LOCATION]`).
   - Robust `None`-last sorting across ascending and descending directions.
3. **Django REST API**:
   - `GET /api/disagreements/` with parameter validation (`org`, `reason`, `sort`).
   - Strict tenant isolation enforced in database queries and JSON serialization.
   - Dynamic summary metrics calculation before applying reason filters.
   - HTTP 400 responses with clear error messages for invalid query parameters.
4. **React Dashboard**:
   - Organization toggle (`ORG-A` / `ORG-B`) with instant tenant switching.
   - 8 dynamic summary cards (Total Disagreements + 7 category cards). Clicking any card filters the table; clicking Total Disagreements clears the filter.
   - Accessible sortable table headers with keyboard navigation (`Tab`, `Space`, `Enter`) and WAI-ARIA `aria-sort`.
   - Indian Rupee currency formatting (`₹1,12,837.06`) and `N/A` for missing values.
   - Request cancellation via `AbortController` to eliminate stale data and race conditions.
   - User-friendly loading spinner, zero-result empty card, and error banner with retry connection button.

---

## 7. Features Intentionally Not Implemented

To keep the application simple, maintainable, and aligned with a fresher-level assessment:
- **No User Authentication / Login System**: The assignment requires multi-tenant data isolation driven by the organization identifier (`org=ORG-A|ORG-B`), not user credentials or OAuth.
- **No External Database Server**: Used SQLite instead of PostgreSQL or MySQL to ensure zero-setup cloning and rapid local testing.
- **No Manual Disagreement Resolution / Editing**: The dashboard is an audit and inspection tool; editing historical source records directly in the UI is intentionally not implemented.
- **No Heavy CSS Frameworks**: Built using clean, native CSS without Tailwind, Bootstrap, or Material-UI to keep the bundle small and maintainable.

---

## 8. AI Assistance Disclosure

In accordance with Section 13 of the assessment guidelines:
- **Assistance Used**: An AI coding assistant (Google Antigravity) was used as a pair programmer and mentor throughout development.
- **Human Implementation & Review**:
  - Reviewed and approved all 16 development stages sequentially.
  - Specified business requirements, dataset anomalies (e.g., `REC-1055` split, `REC-1042` duplicate, `REC-1077` cross-tenant masking, `REC-1019` voided record).
  - Validated all 45 automated pytest tests and terminal command outputs.
  - Inspected the source code, component hierarchy, and database schemas.
- **Verification**: Every feature was verified locally in the project workspace through automated pytest test suites, database row count audits, SHA-256 hash checks on original CSV files, and live browser testing. Fresh-clone verification from an external GitHub repository remains pending until the remote repository is created and pushed in the subsequent stage.
- **Deployment Status**: The project runs locally in a self-contained development environment. No external GitHub repository or cloud deployment has been configured.

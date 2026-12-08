# DNSC e-Clearance Hub

**IT312 — Integrative Programming and Technologies | Track A**  
Davao del Norte State College (DNSC)

[![Frontend](https://img.shields.io/badge/Frontend-Vercel-000000)](https://dnsc-eclearance-hub-frontend.vercel.app/) [![Backend](https://img.shields.io/badge/Backend-Railway-6B46C1)](https://dnsc-eclearance-hub-production.up.railway.app/health) [![API](https://img.shields.io/badge/API-FastAPI-009688)](https://dnsc-eclearance-hub-production.up.railway.app/docs) [![Tests](https://img.shields.io/badge/Recorded%20regression-337%20passed-107C54)](docs/evidence/regression-results.txt)

A centralized digital clearance platform that integrates campus office records, enables students to monitor their clearance requirements remotely, and gives authorized personnel a consistent way to manage, verify and report clearance decisions.

> **Project status (December 9, 2026):** Official instructor starter-kit integration merged into `main`. Railway backend and Vercel production frontend deployments reported successful. The committed regression evidence records 337 passing tests and one deprecation warning. Deployed user workflows, scheduled execution, persistence verification and external evaluation must still be confirmed through acceptance testing. This is an academic demonstration using synthetic records, not a live institutional student information system.

## Live application

| Service | Address |
| --- | --- |
| Web application | [DNSC e-Clearance Hub](https://dnsc-eclearance-hub-frontend.vercel.app/) |
| REST API | [Railway backend](https://dnsc-eclearance-hub-production.up.railway.app/) |
| API health | [/health](https://dnsc-eclearance-hub-production.up.railway.app/health) |
| Interactive API documentation | [Swagger UI](https://dnsc-eclearance-hub-production.up.railway.app/docs) |
| OpenAPI schema | [openapi.json](https://dnsc-eclearance-hub-production.up.railway.app/openapi.json) |
| Source repository | [TipTopMaestro/DNSC-eClearance-Hub](https://github.com/TipTopMaestro/DNSC-eClearance-Hub) |

Access to authenticated features requires an account provisioned by the project administrator. Passwords and confidential keys are not published here.

## Contents

- [Overview and features](#overview-and-features)
- [Technology stack](#technology-stack)
- [Architecture and clearance workflow](#architecture-and-clearance-workflow)
- [Role-based access](#role-based-access)
- [Repository structure](#repository-structure)
- [Local installation and initialization](#local-installation-and-initialization)
- [Official starter kit and data mapping](#official-starter-kit-and-data-mapping)
- [Secure file exchange and imports](#secure-file-exchange-and-imports)
- [Automation and scheduling](#automation-and-scheduling)
- [REST API reference](#rest-api-reference)
- [Cloud deployment](#cloud-deployment)
- [Testing and acceptance](#testing-and-acceptance)
- [Security and operational limitations](#security-and-operational-limitations)
- [Team contribution workflow](#team-contribution-workflow)
- [Troubleshooting](#troubleshooting)
- [Academic deliverables and documentation](#academic-deliverables-and-documentation)

## Overview and features

Traditional clearance requires students to visit multiple offices and collect physical signatures, often without knowing which requirements remain outstanding. DNSC e-Clearance Hub centralizes that information and connects existing office data sources rather than replacing every office system.

- **Student Hub:** View the official student profile, per-office decisions, HOLD reasons, overall clearance and deadline; generate a signed QR clearance slip when all requirements are satisfied.
- **Staff Hub:** View the student masterlist, record assigned-office holds and clearances, verify clearance slips, and import signed Library or Accounting exports when authorized. Registrar staff can download reports.
- **Admin Hub:** Synchronize Registrar records, manage clearance periods, inspect synchronization and import history, review rejections and audits, verify slips, and export reports.
- **Integrations:** Official Registrar REST/JSON source, Library XML and Accounting CSV adapters, and Nager.Date Philippine holiday data.
- **Automation:** Signed drop-folder batches, transactional imports, archive recovery, rejection directories, timestamped logs and daily masked HOLD summaries.
- **Emerging technologies:** Installable Progressive Web App (PWA) with a public offline fallback; digitally signed QR-based clearance slips with online verification.

The design follows KISS, DRY and YAGNI: a modular FastAPI backend, one SQLite database, one shared secure import service and a unified static frontend. The browser communicates only with the Hub REST API.

## Technology stack

| Layer | Technology |
| --- | --- |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Persistence | SQLite, `sqlite3`, parameterized SQL and transactions |
| Frontend | HTML5, vanilla JavaScript ES modules, Fetch API, Tailwind CSS 4.3.5 |
| Integration | HTTPX, JSON, CSV, XML, `defusedxml` |
| Security | Salted PBKDF2-HMAC-SHA256 password hashes, expiring opaque bearer tokens, RBAC, Fernet, HMAC-SHA256 |
| Emerging technology | PWA, service worker, QR generation using `qrcode` and Pillow |
| Automation | Python scripts, Windows Task Scheduler or equivalent external scheduler |
| Testing | pytest, FastAPI TestClient, manual browser acceptance testing |
| Deployment | Railway (backend and persistent volume), Vercel (static frontend) |
| Collaboration | Git, GitHub, feature branches and reviewed pull requests |

## Architecture and clearance workflow

```mermaid
flowchart TD
    R[Official Registrar REST API] --> RC[Registrar client and mapper]
    H[Nager.Date public holidays] --> DL[Deadline service]
    L[Library XML and manifest] --> IN[Signed import entry points]
    C[Accounting CSV and manifest] --> IN
    IN --> V[Shared manifest verifier and import pipeline]
    V --> S[Business services and repositories]
    RC --> S
    DL --> S
    A[Scheduled drop-folder processor] --> IN
    F[Student / Staff / Admin PWA] <-->|HTTPS / REST| API[FastAPI routers and authorization]
    API --> S
    API --> IN
    S <--> DB[(SQLite)]
    S --> Q[Signed QR slip and report generation]
    A --> AR[Archive / rejected / logs / daily reports]
```

### Clearance rules

The required offices are **Registrar, Library, Accounting and Student Affairs**. Registrar synchronization establishes the authoritative student masterlist; it does not automatically clear the Registrar office. Library and Accounting records can be imported or managed by their authorized staff. Student Affairs decisions are maintained through authenticated manual sign-offs.

| Condition | Result |
| --- | --- |
| All four offices have CLEARED decisions | Overall CLEARED |
| At least one office has a HOLD | Overall HOLD |
| An office has no recorded decision | Treat that office as HOLD |
| Library has unreturned books or unpaid fines | Library HOLD |
| Accounting has a positive outstanding balance | Accounting HOLD |

A HOLD must have a reason. A student can request a clearance slip only when the relevant clearance requirements are complete. Verification checks the signed token, expiry, revocation and current clearance status. An unresolved new HOLD can invalidate an existing slip; resolving the HOLD may restore validity if the slip is unexpired and has not been explicitly revoked.

Clearance deadlines are calculated using Philippine working days, excluding weekends, public holidays obtained from Nager.Date and configured additional non-working dates. Period updates use version checks to prevent stale forms from silently overwriting newer settings.

## Role-based access

| Operation | STUDENT | STAFF | ADMIN |
| --- | --- | --- | --- |
| Login, own account, logout | Yes | Yes | Yes |
| View current deadline | Yes | Yes | Yes |
| View own profile and clearance | Yes | — | — |
| Issue own clearance slip | Yes | — | — |
| View student masterlist | — | Yes | — |
| Inspect or update office clearance | — | Assigned office | — |
| Upload signed office export | — | Library / Accounting only | — |
| Verify a clearance slip | — | Yes | Yes |
| Download clearance reports | — | Registrar only | Yes |
| Synchronize Registrar | — | — | Yes |
| Create and update periods | — | — | Yes |
| Inspect integration, rejection and audit history | — | — | Yes |

A single login page routes the user according to the authenticated account's role and office. Frontend guards assist navigation, but the backend independently enforces all permissions. Users cannot select their own role at login.

## Repository structure

```text
DNSC-eClearance-Hub/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point
│   │   ├── config.py                # Environment configuration
│   │   ├── database.py              # Schema and transactions
│   │   ├── schemas.py               # Validated request/data models
│   │   ├── routers/                 # REST endpoints
│   │   ├── services/                # Business logic
│   │   ├── repositories/            # Database access
│   │   ├── integrations/            # Registrar / holiday API clients
│   │   ├── importers/               # XML, CSV and import pipeline
│   │   ├── mappers/                 # Official source transformations
│   │   ├── security/                # Authentication and cryptography
│   │   └── utils/                   # Validation, dates and masking
│   ├── automation/
│   │   ├── process_drop.py
│   │   └── daily_summary.py
│   ├── mock_sources/starter_kit/    # Original instructor synthetic data
│   ├── scripts/                    # Setup, preview, signing and CLI utilities
│   ├── tests/                      # Automated regression suite
│   ├── data/                       # Generated private data (ignored)
│   ├── logs/                       # Generated local logs (ignored)
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── index.html, login.html
│   ├── forbidden.html, offline.html
│   ├── manifest.json, sw.js
│   ├── assets/                     # CSS source, icons and images
│   ├── components/                 # Shared UI and layout
│   ├── config/                     # Navigation configuration
│   ├── core/                       # API, authentication and portal logic
│   ├── features/                   # Reusable workflows
│   ├── services/                   # REST endpoint wrappers
│   ├── utils/
│   ├── pages/                      # Student, Staff, Admin and auth pages
│   ├── scripts/build-public.mjs
│   ├── package.json, package-lock.json
│   └── dist/                       # Generated public deployment (ignored)
├── docs/
│   ├── api_specification.md
│   ├── data_mapping.md
│   ├── frontend_architecture.md
│   └── evidence/regression-results.txt
├── .gitattributes
├── .gitignore
└── README.md
```

Generated directories and `.env` are not included in a fresh clone. The original starter kit is retained; there is no legacy student seeder or alternative legacy import format.

## Local installation and initialization

### 1. Prerequisites and clone

Install Git, a compatible Python version, Node.js and npm. The recorded regression run used Python 3.14.7 on Windows; use a Python runtime compatible with `backend/requirements.txt`. Node.js 20+ is recommended for the frontend build. A code editor such as VS Code is useful.

```powershell
git clone https://github.com/TipTopMaestro/DNSC-eClearance-Hub.git
cd DNSC-eClearance-Hub
git switch main
git pull --ff-only origin main
```

For an existing checkout, review `git status` and commit or safely stash your work before switching branches. Do not overwrite a working database or `.env` when updating the code.

### 2. Install backend dependencies

**Windows PowerShell, from the repository root:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
cd backend
python -m pip install -r requirements.txt
```

**macOS / Linux, from the repository root:**

```bash
python3 -m venv .venv
source .venv/bin/activate
cd backend
python -m pip install -r requirements.txt
```

If activation is unavailable, use the virtual environment's Python executable directly. Run backend commands from `backend/` so relative paths resolve consistently.

### 3. Configure `backend/.env`

Copy the template only when `.env` does not already exist:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

On Linux/macOS: `test -f .env || cp .env.example .env`.

Generate the four confidential application keys and a separate Registrar API key:

```powershell
python -m scripts.generate_keys
python -c "import secrets; print(secrets.token_hex(32))"
```

Paste the generated values into the corresponding fields below. The last command supplies the Registrar key. Do not commit `.env` or copy secrets into the frontend.

```dotenv
APP_NAME=DNSC e-Clearance Hub
DATABASE_PATH=data/starter_kit.db
AUTOMATION_LOG_DIR=logs

REGISTRAR_API_URL=http://127.0.0.1:8001/api/v1
REGISTRAR_API_KEY=
REGISTRAR_PAGE_SIZE=10

HOLIDAYS_API_URL=https://date.nager.at/api/v3
CLEARANCE_WORKING_DAYS=10
HOLIDAYS_CACHE_SECONDS=21600
EXTRA_NON_WORKING_DATES=
TOKEN_EXPIRY_MINUTES=30
FRONTEND_ORIGINS=http://127.0.0.1:5500,http://localhost:5500

EXCHANGE_KEY_LIBRARY=
EXCHANGE_KEY_ACCOUNTING=
SLIP_SIGNING_KEY=
FERNET_KEY=

IMPORT_PERIOD_ID=
IMPORT_TERM=1S 2026-2027
ENABLE_STARTER_IMPORTS=true
STARTER_HMAC_KEY=it312-starter-demo-key-change-me
```

`data/starter_kit.db` is a suggested fresh demonstration database path; the checked-in template defaults to `data/clearance.db`. Preserve the path and keys for an existing compatible database. A new Fernet key cannot decrypt data encrypted under the previous key. Changing signing keys may invalidate existing signatures. Set `IMPORT_PERIOD_ID` after creating the clearance period.

The public starter key is **only** for the two original instructor manifests, whose signatures are allow-listed by the verifier. New exports must be signed using distinct, confidential office keys. Do not use the starter key as an office key. Disable starter imports when they are no longer needed.

### 4. Start local services

Open separate terminals from the repository root. In terminals that run backend Python, activate `.venv` first.

**Terminal A — Official mock Registrar API (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
$env:REGISTRAR_API_KEY = "<same Registrar key from backend/.env>"
$env:PORT = "8001"
python mock_sources/starter_kit/registrar_mock_api.py
```

The standard-library mock server reads the key from its process environment, not automatically from the Hub `.env`. On Linux/macOS, use `export REGISTRAR_API_KEY=...` and `PORT=8001 python mock_sources/starter_kit/registrar_mock_api.py`. Keep the mock server private. The mock must be running for Registrar synchronization.

**Terminal B — FastAPI:**

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

FastAPI initializes the required database tables on startup. The live holiday integration needs access to the configured holidays API.

**Terminal C — Frontend build and static server:**

```powershell
cd frontend
npm ci
npm run build:public
python -m http.server 5500 --bind 127.0.0.1 --directory dist
```

For active frontend editing, instead serve the `frontend/` source directory after running `npm run build`, and run `npm run dev` in another terminal to watch Tailwind CSS changes. `npm run dev` is a CSS watcher, not a web server. `npm run build:public` compiles CSS and copies public files to `dist/`; rebuild it after source changes. Do not serve the entire repository or use `file://` URLs.

| Local service | URL |
| --- | --- |
| Application | http://127.0.0.1:5500/ |
| Login | http://127.0.0.1:5500/login.html |
| API | http://127.0.0.1:8000/api/v1 |
| Health | http://127.0.0.1:8000/health |
| Swagger | http://127.0.0.1:8000/docs |
| Registrar health | http://127.0.0.1:8001/api/v1/health |

The mock Registrar has no Swagger interface. Stop local processes with Ctrl+C.

### 5. Provision accounts and synchronize data

From `backend/`, with the configured database and virtual environment:

```powershell
python -m scripts.seed_users
```

Enter individual passwords when prompted (12–128 characters). Existing matching accounts are skipped. The script does not seed fictional clearance decisions or a clearance period; `student01` is deferred until the student exists in the masterlist.

| Username | Role | Assignment |
| --- | --- | --- |
| `admin01` | ADMIN | Administration |
| `registrar01` | STAFF | REGISTRAR |
| `library01` | STAFF | LIBRARY |
| `accounting01` | STAFF | ACCOUNTING |
| `affairs01` | STAFF | STUDENT_AFFAIRS |
| `student01` | STUDENT | Synthetic student `2026-29417` |

Log in as Admin and run **Synchronize Registrar**. The supplied dataset contains 40 students (39 ENROLLED and 1 LOA); expect 40 accepted and no rejected students with the original source.

Run `python -m scripts.seed_users` again to create `student01` after synchronization. Do not share the passwords in this README, commit history, screenshots or public evaluation forms.

### 6. Create and configure the clearance period

In the Admin portal, create a period named exactly `1S 2026-2027`, with the intended start date and working-day count. Choose a start date on or before the current Philippine date when immediate portal access is required. The backend calculates the deadline. Record the actual returned `period_id`.

Update `.env`:

```dotenv
IMPORT_PERIOD_ID=1
IMPORT_TERM=1S 2026-2027
```

Replace `1` with the actual period ID. Restart FastAPI after changing environment configuration. The import service requires both values to match the selected database period. Do not change semester routing while older batches are still awaiting processing.

### 7. Verify and import the original files

From `backend/`:

```powershell
python -m scripts.preview_imports 1
```

The verified preview does not write clearance records or consume a nonce. When the masterlist and period are configured correctly, expect 24 accepted / 5 rejected Library records and 39 accepted / 3 rejected Accounting records.

Use any one of the three import paths in the following sections to apply the original batches. Do not submit the same manifest again expecting another successful import.

## Official starter kit and data mapping

The instructor-provided [starter kit](backend/mock_sources/starter_kit/README.md) is the single source contract for the integration. All supplied records are synthetic. Preserve the original signed exports byte-for-byte, including line endings and encoding.

| File or directory (within `backend/mock_sources/starter_kit/`) | Purpose |
| --- | --- |
| `registrar_mock_api.py` | Standard-library mock REST server |
| `registrar_students.json` | 40 student master records |
| `drop_folder/library_export_2026-11-20.xml` | 29 Library borrower records |
| `drop_folder/accounting_balances_2026-11-20.csv` | 42 Accounting records |
| `drop_folder/*.manifest.json` | Original signed sidecars |
| `tamper_tests/` | Deliberately altered Accounting source and original manifest |
| `verify_manifest.py` | Instructor's reference verification script |

### Data contracts

| Source | Fields and mapping |
| --- | --- |
| Registrar JSON | `student_id`, `last_name`, `first_name`, `middle_initial`, `program_code`, `program_name`, `year_level`, `email`, `status` → common student master record |
| Library XML | `<borrowers>` with `exported` and `branch` attributes; `<borrower card="...">` with `name`, `studentNo`, `program`, `yearLevel`, `email`, `lastBorrowed`, `unreturnedBooks`, `unpaidFines` → Library clearance decision |
| Accounting CSV | `StudentNo,Name,Term,Assessed,Paid,Balance,LastPaymentDate` → Accounting clearance decision |

Student IDs follow `YYYY-NNNNN` (four digits, a hyphen and five digits). Registrar program codes map IT → BSIT, IS → BSIS, AGRI → BSA, CRIM → BSCRIM and EDMATH → BSED-MATH. LOA is preserved as an enrollment status; it does not automatically remove a student from clearance processing.

The parsers validate record structure, allowed values, dates, IDs, amounts and duplicate students. Accounting money uses decimal arithmetic; amounts must be consistent with assessed fees minus payments. Valid records match the synchronized masterlist. A valid but different Accounting term rejects the batch. Original starter fixtures are restricted to `1S 2026-2027`.

| Original source | Total | Expected accepted | Expected rejected |
| --- | ---: | ---: | ---: |
| Registrar JSON | 40 | 40 | 0 |
| Library XML | 29 | 24 | 5 |
| Accounting CSV | 42 | 39 | 3 |
| **Office file records** | **71** | **63** | **8** |

These are expected results for the unmodified instructor data with the synchronized masterlist and correct term; they are not a claim about the current cloud database contents.

The Registrar API exposes public `/api/v1/health` and API-key-protected `/api/v1/students?page=1&size=10` and `/api/v1/students/{student_id}`. Page size is 1–20. The mock deliberately returns temporary 503 responses every tenth request with a Retry-After header. The Hub handles API errors, bounded retries, pagination and invalid responses before persisting the synchronized data.

See [data mapping](docs/data_mapping.md) for additional details.

## Secure file exchange and imports

### Manifest contract and verification

Each source file must have an original sidecar named `<source-filename>.manifest.json`. The official seven fields are:

| Field | Meaning |
| --- | --- |
| `file` | Exact original source filename |
| `source` | `library` or `accounting` |
| `sha256` | SHA-256 digest of the original file bytes |
| `record_count` | Number of source records, including invalid individual records |
| `created_at` | Offset-aware ISO 8601 source timestamp |
| `nonce` | Unique 32-character lowercase hexadecimal identifier |
| `signature` | HMAC-SHA256 signature of the other six fields |

Canonical signing uses UTF-8 JSON with sorted keys and compact separators (`(',', ':')`), ASCII escaping and no non-finite values. The signature is computed over metadata without `signature`; the digest is computed over the actual source bytes. Source files are limited to 1,000,000 bytes and manifests to 16,384 bytes.

All import paths share `app.services.import_service.import_signed_file()`. Verification precedes source-record parsing. The service checks source office, configured period, signed record count, persistent nonce and source timestamp. Valid records, rejected-record logs, import metadata, nonce receipts and decision audits are saved in one transaction. Authenticated browser uploads also retain Staff identity. A database failure rolls back the transaction.

```mermaid
flowchart LR
    CLI[CLI] --> S[Shared signed import service]
    UI[Staff multipart upload] --> S
    AUTO[Drop-folder automation] --> S
    S --> V{Signature / hash / routing / replay valid?}
    V -->|No| X[Reject entire batch]
    V -->|Yes| P[Parse and map source records]
    P --> T[Transactional accepted records and rejection logs]
    T --> DB[(SQLite / audits / nonce receipts)]
```

Accepted batches may contain rejected individual rows. Rejected or absent student rows preserve previous decisions; missing decisions remain HOLD. Imports are incremental, not full database replacements. An authenticated batch with zero accepted rows can still consume its nonce and advance the source timestamp.

### Method A — Staff browser upload

Log in as Library or Accounting staff. Open **Import Records**, select the original XML/CSV source and matching signed JSON sidecar, then choose **Verify and import records**. The frontend uses multipart FormData and the current period; the backend enforces the configured permitted period.

### Method B — Command-line import

From `backend/` (PowerShell):

```powershell
$source = "mock_sources/starter_kit/drop_folder"
$periodId = 1  # Use the actual configured period ID.

python -m scripts.import_file `
    "$source/library_export_2026-11-20.xml" `
    "$source/library_export_2026-11-20.xml.manifest.json" `
    --period-id $periodId

python -m scripts.import_file `
    "$source/accounting_balances_2026-11-20.csv" `
    "$source/accounting_balances_2026-11-20.csv.manifest.json" `
    --period-id $periodId
```

Use this method only for an authorized operator with backend access. It calls the same service directly without an HTTP request.

### Method C — Automated drop-folder import

Publish complete original or newly signed file pairs to the operational drop directory as described in [Automation and scheduling](#automation-and-scheduling).

### Signing a genuinely new export

The office-side signing utility exists for new exports. In a real integration the sending office holds its own exchange key and signs the file before delivery. The Hub must not re-sign received files to bypass failed verification.

Example using synthetic Accounting data, from `backend/` in PowerShell:

```powershell
$batch = "accounting-" + [guid]::NewGuid().ToString("N")
New-Item -ItemType Directory -Force -Path "data/staging/$batch", "data/drop" | Out-Null
$file = "data/staging/$batch/accounting_update.csv"
@'
StudentNo,Name,Term,Assessed,Paid,Balance,LastPaymentDate
2026-29417,"Navarro, Mark",1S 2026-2027,9200.00,9200.00,0.00,
'@ | Set-Content -Path $file -Encoding utf8

python -m scripts.sign_import "$file" ACCOUNTING
if ($LASTEXITCODE -eq 0) {
    Move-Item "data/staging/$batch" "data/drop/$batch"
}
```

The utility creates `accounting_update.csv.manifest.json`, generates a new nonce and timestamp, and refuses to overwrite an existing sidecar. Use the Library office argument `LIBRARY` with a valid new XML export. Do not re-sign the instructor's original exports or use this utility on untrusted incoming files.

## Automation and scheduling

### Operational directories

The processor expects exactly one source file and its corresponding sidecar in each published batch directory. Prepare both files under `data/staging/` and move the complete directory into `data/drop/` on the same filesystem.

```text
backend/data/
├── staging/
├── drop/
│   └── example-batch/
│       ├── accounting_update.csv
│       └── accounting_update.csv.manifest.json
├── processing/
├── archive/
├── rejected/
└── reports/
```

To publish an unmodified original Library batch locally (PowerShell, from `backend/`):

```powershell
$source = "mock_sources/starter_kit/drop_folder"
$file = "library_export_2026-11-20.xml"
$batch = "library-" + [guid]::NewGuid().ToString("N")
New-Item -ItemType Directory -Force -Path "data/staging/$batch", "data/drop" | Out-Null
Copy-Item "$source/$file" "data/staging/$batch/"
Copy-Item "$source/$file.manifest.json" "data/staging/$batch/"
Move-Item "data/staging/$batch" "data/drop/$batch"
```

Skip this if the same original nonce was already imported, unless intentionally testing replay rejection. Use the corresponding Accounting filename for an Accounting batch.

Run the existing processor:

```powershell
python -m automation.process_drop
```

| Output location | Purpose |
| --- | --- |
| `data/processing/` | Internally claimed UUID directories; interrupted work awaiting retry |
| `data/archive/` | Successfully committed original pairs, named by batch UUID |
| `data/rejected/` | Invalid, tampered or replayed batches |
| `data/reports/hold-summary-YYYY-MM-DD.json` | Daily masked HOLD summary (Philippine date) |
| `logs/automation.log` | Timestamped activity; configurable through `AUTOMATION_LOG_DIR` |

The processor reports `processed`, `rejected` and `deferred` batch counts. It returns a nonzero exit status for deferred failures. A committed batch left in its original processing directory can recover its archive move without another clearance write; a separately submitted duplicate is rejected. Restrict access to all operational directories. Run one processor at a time and submit chronological updates for the same office, since older or equal signed timestamps are rejected.

### Local scheduling (Windows Task Scheduler)

1. Obtain the virtual environment's absolute Python path with `python -c "import sys; print(sys.executable)"`.
2. Open `taskschd.msc` and create a daily task, for example at 6:00 PM Philippine time after office exports are available.
3. Set **Program/script** to that Python executable; **Add arguments** to `-m automation.process_drop`; **Start in** to the absolute `backend` directory.
4. Set overlapping instances to **Do not start a new instance**. Run the task manually once and verify its exit status, logs, archive and daily report.

On Linux, an equivalent cron entry can invoke the virtual environment's Python from the absolute backend directory. Scheduling is external to FastAPI; starting Uvicorn alone does not start a scheduler.

## REST API reference

**Local base URL:** `http://127.0.0.1:8000/api/v1`  
**Deployed base URL:** `https://dnsc-eclearance-hub-production.up.railway.app/api/v1`

There are **23 business endpoints**, plus the root and health routes. All non-public operations require a valid bearer token.

| Method | Endpoint relative to `/api/v1` | Access | Success |
| --- | --- | --- | ---: |
| POST | `/auth/login` | Public | 200 |
| GET | `/auth/me` | Authenticated | 200 |
| POST | `/auth/logout` | Authenticated | 200 |
| GET | `/students/me` | STUDENT | 200 |
| GET | `/clearance/me` | STUDENT | 200 |
| GET | `/deadlines/current` | Authenticated | 200 |
| GET | `/staff/students` | STAFF | 200 |
| GET | `/staff/clearance/{student_id}` | STAFF | 200 |
| PATCH | `/staff/clearance/{student_id}` | STAFF | 200 |
| POST | `/staff/imports` | Library / Accounting STAFF | 201 |
| POST | `/admin/sync/registrar` | ADMIN | 200 |
| GET | `/admin/sync/registrar` | ADMIN | 200 |
| GET | `/admin/sync/registrar/{sync_id}/rejections` | ADMIN | 200 |
| GET | `/admin/periods` | ADMIN | 200 |
| POST | `/admin/periods` | ADMIN | 201 |
| PATCH | `/admin/periods/{period_id}` | ADMIN | 200 |
| GET | `/admin/imports` | ADMIN | 200 |
| GET | `/admin/rejections` | ADMIN | 200 |
| GET | `/admin/audit` | ADMIN | 200 |
| GET | `/reports/clearance/periods` | ADMIN / Registrar STAFF | 200 |
| GET | `/reports/clearance` | ADMIN / Registrar STAFF | 200 |
| POST | `/slips` | STUDENT | 201 |
| POST | `/slips/verify` | STAFF / ADMIN | 200 |

`GET /` and `GET /health` are public and are outside the `/api/v1` prefix.

### Request conventions

- Login accepts JSON `username` and `password`; protected requests use `Authorization: Bearer <access_token>`.
- Clearance queries and Staff updates use a positive `period_id` as required by the endpoint. Staff PATCH accepts `status` and `reason`; HOLD requires a nonempty reason, CLEARED requires a null or omitted reason.
- Period creation accepts `name`, `start_date` (YYYY-MM-DD) and `working_days`. Period updates additionally require the current `version`.
- Staff imports use `POST /staff/imports?period_id=...`, `multipart/form-data`, with file parts named `file` and `manifest`. The browser supplies the multipart boundary. Unsigned raw-file uploads are not supported.
- Registrar sync history uses `limit` (default 50, maximum 100) and optional `before` cursor. Other administrative history/rejection lists use `limit` (default 100, maximum 100) and `offset`.
- Reports require `period_id` and support `format=csv`, `json` or `xml` (default CSV). Download responses include `Content-Disposition`.
- Slip issuance accepts JSON `period_id`; verification accepts JSON `token`. An authorized request may return HTTP 200 with `valid: false` for an invalid slip.

| HTTP status | Meaning |
| --- | --- |
| 200 / 201 | Successful request or created resource |
| 400 | Invalid business data, manifest, signature, file hash or source contract |
| 401 | Missing, invalid or expired authentication |
| 403 | Unauthorized role or office |
| 404 | Resource not found |
| 409 | Conflict, e.g. repeated nonce, outdated batch, stale period update or incomplete clearance for slip issuance |
| 413 | Upload too large |
| 415 | Unsupported upload content type |
| 422 | Request validation error |
| 429 | Login rate limit reached |
| 5xx | Server or integration failure; inspect the relevant logs |

For precise request and response schemas, consult the [running Swagger UI](https://dnsc-eclearance-hub-production.up.railway.app/docs) and [API specification](docs/api_specification.md). To test a protected operation in Swagger, authenticate and paste the raw access token into the authorization dialog without a second Bearer prefix.

## Cloud deployment

The current deployment uses the same monorepo and two hosting services. Backend secrets and persistent data stay on Railway; Vercel serves only the generated static public application.

```mermaid
flowchart TD
    G[GitHub main branch] --> V[Vercel frontend / dist]
    G --> R[Railway backend / backend]
    V <-->|HTTPS REST| R
    subgraph Railway
        R --> M[Private mock Registrar 127.0.0.1:8001]
        R <--> D[(Volume mounted at /app/data)]
        P[Authorized automation command] --> D
        P --> R
    end
    R --> H[Nager.Date]
```

### Railway backend configuration

| Setting | Value |
| --- | --- |
| Repository | `TipTopMaestro/DNSC-eClearance-Hub` |
| Branch | `main` |
| Root Directory | `backend` (or `/backend` in dashboard input) |
| Builder | Railpack |
| Custom build command | Empty; use automatic Python dependency installation |
| Healthcheck | `/health` |
| Replicas | 1 |
| Persistent volume | `/app/data` (500 MB at last inspection) |
| Public domain | `dnsc-eclearance-hub-production.up.railway.app` |

Watch Paths are deployment triggers, not the build root. Configure Root Directory explicitly. Do not use the frontend npm build command on this service.

Current start command:

```bash
PORT=8001 python mock_sources/starter_kit/registrar_mock_api.py & exec python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
```

The academic deployment runs the instructor mock on loopback inside the backend container, while FastAPI listens on the platform-provided public service port. Those ports must differ. The mock is not a real Registrar service, and `/health` checks the Hub startup rather than independently supervising the mock process.

Configure Railway Variables using the local environment template, with cloud-specific overrides:

```dotenv
DATABASE_PATH=/app/data/starter_kit.db
AUTOMATION_LOG_DIR=/app/data/logs
REGISTRAR_API_URL=http://127.0.0.1:8001/api/v1
FRONTEND_ORIGINS=https://dnsc-eclearance-hub-frontend.vercel.app
IMPORT_TERM=1S 2026-2027
```

Set `REGISTRAR_API_KEY`, both distinct confidential `EXCHANGE_KEY_*` values, `SLIP_SIGNING_KEY`, `FERNET_KEY`, and the other relevant settings through Railway. Set `IMPORT_PERIOD_ID` to the actual deployed period ID; enable starter verification only for the original demonstration fixtures as described above. Do not expose confidential environment values in deployment logs or screenshots. If local origins are needed temporarily, add them explicitly to the comma-separated CORS list.

A new deployment database must be initialized separately. Do not delete or replace an existing volume to resolve a configuration error. Preserve the original database encryption key when restoring or migrating an existing database.

### Vercel frontend configuration

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Framework preset | Other |
| Root directory | `frontend` |
| Install command | `npm ci` |
| Build command | `npm run build:public` |
| Output directory | `dist` |
| Public domain | `dnsc-eclearance-hub-frontend.vercel.app` |

`frontend/core/config.js` selects the local API when the frontend hostname is `localhost` or `127.0.0.1`; all other hostnames use the absolute production API URL:

```javascript
const isLocal = ["localhost", "127.0.0.1"]
    .includes(window.location.hostname);

export const API_BASE_URL = isLocal
    ? "http://127.0.0.1:8000/api/v1"
    : "https://dnsc-eclearance-hub-production.up.railway.app/api/v1";

export const TOKEN_KEY = "dnsc_access_token";
```

The scheme (`https://`) is mandatory. Otherwise the browser treats the API domain as a relative Vercel path and returns 404. The Railway CORS list must contain the exact authorized frontend origin, without a path or trailing slash. Do not put server secrets in JavaScript.

### Initialize the deployed database

Install the Railway CLI on the operator's Windows machine and link the existing service:

```powershell
npm install -g @railway/cli
railway login
railway link
railway status
railway ssh
```

Select the existing project, production environment and backend service. SSH opens a remote Linux shell. `railway run` and `railway shell` are not remote database administration commands; they use local execution with Railway variables.

In the remote container:

```bash
cd /app
command -v python || command -v python3
```

If `python` is not found in the SSH shell, first try `python3` and check the existing virtual environment/interpreter path. Use the interpreter that belongs to the running deployment, rather than installing another Python or using an unrelated system interpreter. For example, if `/app/.venv/bin/python` exists, run `source /app/.venv/bin/activate`. The actual path must be verified in the deployed image.

Use that interpreter for the following commands (examples use `python`):

```bash
python -c "from app.config import DATABASE_PATH; print(DATABASE_PATH)"
python -m scripts.check_database
python -c "from urllib.request import urlopen; print(urlopen('http://127.0.0.1:8001/api/v1/health', timeout=5).read().decode())"
```

Verify the database is on the mounted volume. For an uninitialized database, repeat the setup sequence against the **deployed** environment: seed accounts, synchronize Registrar through the deployed Admin portal, create the period, set its import configuration and redeploy, seed the student account, then import the signed file pairs. Skip steps already completed; do not reset the database or delete nonce receipts.

For a first-time automated import, publish original pairs inside Railway using the shipped starter-kit files. Example for Library (remote shell, from `/app`):

```bash
mkdir -p data/staging data/drop
SOURCE=mock_sources/starter_kit/drop_folder
FILE=library_export_2026-11-20.xml
BATCH=$(mktemp -d data/staging/library-XXXXXX)
cp "$SOURCE/$FILE" "$BATCH/" && \
cp "$SOURCE/$FILE.manifest.json" "$BATCH/" && \
mv "$BATCH" data/drop/
python -m automation.process_drop
```

Use `accounting_balances_2026-11-20.csv` for the Accounting pair. Inspect `data/archive`, `data/rejected`, `data/reports` and `data/logs/automation.log`. Repeated original manifests are expected to be rejected across all entry points.

### Cloud scheduling and persistence

The processor must run inside the backend container, against the same database and operational folders. A separate Railway cron service with its own volume would not automatically share this SQLite database.

For the academic demonstration, a configured Windows Task Scheduler can invoke the remote processor using the Railway CLI. Test noninteractive SSH under the scheduled Windows account, select the existing service, and use the actual verified remote interpreter path. Example, if `python` is available to the remote command shell:

```powershell
railway ssh -- sh -c 'cd /app && python -m automation.process_drop'
```

Configure a daily schedule, prevent overlapping runs and verify the remote command exit code and persisted log/report. This approach depends on an available, connected and authenticated operator computer; it is not an independent always-on cloud scheduler. The repository does not itself schedule tasks at startup. An institutional deployment would need independently supervised integrations and scheduling.

After redeployment, verify existing accounts, masterlist, decisions, receipts, archives and reports survive. Keep one backend replica and one automation runner for the current SQLite design. Back up the database and operational files securely before migration or restoration.

## Testing and acceptance

### Automated regression

From `backend/` with the virtual environment and valid test configuration:

```powershell
python -m pytest tests/ --collect-only -q
python -m pytest tests/ -q --tb=short
```

The committed [regression evidence](docs/evidence/regression-results.txt) records:

```text
337 passed, 1 warning in 160.15s (0:02:40)
```

The warning concerns Starlette TestClient's httpx deprecation. This is a recorded integration-branch test baseline now included in `main`, not a new execution of the latest deployment commit. Re-run the suite after changes. Tests use isolated databases and test signing keys; they should not operate on the live cloud database.

Targeted import and integrity verification:

```powershell
python -m pytest tests/test_secure_imports.py tests/test_staff_imports.py tests/test_automation.py tests/test_sign_import.py tests/test_clearance_integrity.py -v --tb=short
```

Useful read-only checks:

```powershell
python -m scripts.check_database
python -m scripts.check_clearance 2026-29417 1
python -m scripts.preview_imports 1
```

Use the actual configured period ID. The development reset utility is destructive and deliberately restricted to its designated local `data/clearance.db` path. Never use a reset to bypass replay protection, and never reset a deployed database as part of ordinary setup.

### Manual acceptance checklist

- [✔️] Public HTTPS frontend and backend health work; login reaches the Railway API.
- [✔️] All three roles log in and route correctly; cross-role and cross-office requests are denied.
- [✔️] Registrar sync handles the original 40 students and preserves LOA status.
- [✔️] Current period and holiday-aware working-day deadlines are displayed.
- [✔️] Student can see each office status and HOLD reason; missing decisions are HOLD.
- [✔️] Library and Accounting can import authentic source/manifest pairs; tamper and replay attempts fail.
- [✔️] A genuinely new signed export is processed, archived and audited by automation.
- [✔️] Daily masked HOLD report and scheduled execution are verified.
- [✔️] All four office decisions can be completed and a QR clearance slip can be issued and verified.
- [✔️] A new HOLD invalidates slip verification; expiry and revocation checks behave correctly.
- [✔️] Admin reviews sync history, imports, rejections and audit provenance; CSV/JSON/XML reports download.
- [✔️] Mobile layouts, PWA installation and public offline fallback are tested; no private data is cached.
- [✔️] Database, nonce receipts and archived files persist after redeployment.

Record actual results and screenshots separately. A successful hosting deployment alone does not establish that these acceptance cases have passed.

## Security and operational limitations

- Use synthetic data for demonstrations; never upload actual student records without institutional authorization and appropriate controls.
- Keep `.env`, keys, passwords, tokens, databases, private reports and operational files out of Git. The instructor's public demo key is not a production secret.
- Preserve distinct office signing keys and the database's Fernet key. Rotate credentials through a planned migration, not an ad hoc regeneration.
- Enforce roles and office ownership on the API. Use validated inputs, parameterized SQL and bounded uploads; do not add a route that signs arbitrary received files.
- Keep original signed export bytes intact. Replaying the same nonce across CLI, upload or automation is rejected. Correct data at the source and create a genuinely new signed batch.
- The official Library contract does not contain a signed academic term. Newly signed Library imports rely on trusted configured period routing; do not claim the semester itself is cryptographically signed.
- Keep automation directories trusted and private. Archive recovery applies to the same internally claimed batch, not a new submission. Multiple unordered same-office updates may be rejected as stale.
- The shared frontend stores the current bearer token in `sessionStorage`; protect against XSS and avoid unsafe rendering of source values. The PWA caches only allow-listed public static resources and uses a public offline fallback, not offline private clearance data.
- Mask identifiers in posted reports and keep authorized audit histories private. Use HTTPS for deployment.
- SQLite and the co-located mock are deliberate academic simplicity decisions. Scaling, backups, key management, independent cloud scheduling, institutional data governance and production monitoring require further operational review.

## Team contribution workflow

The group maintains a single frontend and backend, with role-specific directories for parallel work. Suggested implementation ownership (confirm with the team):

| Contributor | Implementation focus |
| --- | --- |
| Backend / integration lead | API, database, official source integration, security and review |
| Member 1 | Shared layout, login, navigation, styling and responsiveness |
| Member 2 | Student dashboard, profile, clearance and slip interface |
| Member 3 | Staff dashboards, holds, office sign-offs, signed uploads and QR verification |
| Member 4 | Admin dashboard, synchronization, periods, reports and monitoring |

Coordinate the official IT312 responsibilities (Project Lead/Solution Architect, API Developer, Data Integration Engineer, Security Engineer and Frontend/QA Developer) separately from frontend task ownership. Each contributor should commit their own work and participate in testing.

`main` is the deployed release branch. Create new feature branches from the current reviewed baseline, or use a synchronized `develop` branch when agreed with the team. The historical `develop` branch may not contain all release changes; verify synchronization before using it as a base.

```powershell
git switch main
git pull --ff-only origin main
git switch -c feature/student-views
# Make and test the assigned changes.
git status
git add frontend/pages/student/
git diff --cached --check
git commit -m "feat: improve student clearance views"
git push -u origin feature/student-views
```

Open a reviewed pull request into the agreed integration/release branch. Coordinate shared module changes, avoid force pushes and preserve uncommitted work. Before deployment, run the regression suite, rebuild the public frontend, review the diff, and verify environment configuration. Do not commit generated `dist/`, compiled CSS, `node_modules/`, `.env`, SQLite files or private evidence.

Frontend contributors should reuse `core/api.js`, `core/auth.js`, `core/portal.js`, `services/`, `features/` and shared components. `core/config.js` centralizes API addresses. See [frontend architecture](docs/frontend_architecture.md) for the existing design.

## Troubleshooting

| Symptom | Resolution |
| --- | --- |
| Railpack cannot detect how to build the app | Set Railway Root Directory to `backend`, remove the npm build command, configure the Python start command. |
| Railway SSH: `python: command not found` | Inspect the installed interpreter/virtual environment and use its path; try `python3` only if it belongs to the deployed environment. |
| Vercel login URL contains Railway domain after the Vercel hostname | Add `https://` to the production URL in `frontend/core/config.js`, rebuild and redeploy. |
| CORS or Failed to fetch | Verify exact frontend origin in Railway `FRONTEND_ORIGINS`, backend health and absolute API base URL. |
| Missing Python dependency or `ModuleNotFoundError: app` | Activate the correct virtual environment; install requirements; run commands from `backend/`. |
| Empty DB or missing tables | Verify `DATABASE_PATH`, current environment and application startup. Initialize only the intended database. |
| Registrar sync fails | Verify mock is running, URL includes `/api/v1`, API key matches and the backend can reach it. |
| No current period / disabled upload fields | Create a started period; confirm login/office; inspect the browser console and current-period response. |
| `Invalid manifest signature` | Use the matching original sidecar and correct verification key. For instructor fixtures enable starter verification with the original demo key; do not re-sign incoming files. |
| `File hash mismatch` | The source bytes differ from the signed export. Restore the authentic original file; check line endings/encoding. |
| HTTP 409 on import | Nonce already consumed or source timestamp is stale. Check import history; do not delete receipts. |
| Import period or term mismatch | Verify the configured ID, exact period name and Accounting Term. Restart/redeploy after variable changes. |
| Automation defers a batch | Check database/configuration, logs and the processing directory; correct the operational failure before retrying. |
| Manifest selector disabled or old UI | Rebuild `dist/`, deploy the updated commit and inspect the loaded JS. Unregister stale service workers or clear site data if necessary (this signs you out). |
| `tailwindcss` not recognized | Run `npm ci` in `frontend/`, then the appropriate npm build script. Close processes holding files if Windows reports EPERM. |
| QR slip cannot be issued | Confirm all four offices are CLEARED for the selected period. |
| Report download fails | Confirm Admin/Registrar role, valid period and allowed output format. |

## Academic deliverables and documentation

| Document | Location |
| --- | --- |
| API specification | [docs/api_specification.md](docs/api_specification.md) |
| Source data mapping | [docs/data_mapping.md](docs/data_mapping.md) |
| Frontend architecture | [docs/frontend_architecture.md](docs/frontend_architecture.md) |
| Recorded regression evidence | [docs/evidence/regression-results.txt](docs/evidence/regression-results.txt) |
| Instructor starter-kit guide | [backend/mock_sources/starter_kit/README.md](backend/mock_sources/starter_kit/README.md) |

Remaining defense and submission work includes the solution design document, architecture and data-flow diagrams, database ERD, user guide, requirements R1–R18 evidence, verified scheduled execution, deployed acceptance results, and external evaluation appendices. The group evaluation calls for 30 external raters: 15 from other IT312 sets, 3 instructors, and 12 from other year levels or institutes, with the required signed rating sheets and photographs. Collect actual evidence; do not claim completion based only on implementation.

### Release roadmap

| Stage | Status |
| --- | --- |
| Core backend, unified role portals and PWA | Implemented |
| Official starter-kit integration, signed Staff uploads and automation | Implemented and merged into `main` |
| Final regression baseline | 337 passing tests recorded |
| Railway and Vercel deployment | Successful deployment statuses confirmed |
| Cloud acceptance, scheduling and persistence checks | Verify in actual deployed environment |
| Final technical documentation, defense and external evaluation | Complete remaining academic deliverables |

---

**DNSC e-Clearance Hub** — IT312 Integrative Programming and Technologies  
Davao del Norte State College  
Repository: [TipTopMaestro/DNSC-eClearance-Hub](https://github.com/TipTopMaestro/DNSC-eClearance-Hub)

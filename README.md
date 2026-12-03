# DNSC e-Clearance Hub

An IT312 — Integrative Programming and Technologies final project for Davao del Norte State College (DNSC). The system integrates campus office records into a centralized digital clearance platform, enabling students to track their clearance, office staff to manage obligations, and administrators to monitor integrations and generate reports.

**Status:** Active development — Tutorial 13.2: unified frontend foundation. Full role interfaces, PWA integration, final testing and evaluation are still in progress.

## Overview

The project is a monorepo with a FastAPI backend and one unified, multi-page web frontend. Students, staff and administrators share a centralized login and API client, but have distinct role-based interfaces. Staff access is further restricted by their assigned office.

### Main features

- Student masterlist synchronization through the Registrar REST API.
- Automated Library XML and Accounting CSV imports with signed manifests, validation, rejection logs and replay protection.
- Manual office sign-offs and holds, including Student Affairs clearance.
- Per-office and overall clearance status, with hold reasons.
- Clearance deadlines calculated using working days and Philippine public holidays from Nager.Date.
- CSV, JSON and XML clearance reports with masked student identifiers.
- Signed QR clearance slips with authenticated verification, expiration and current-clearance checks.
- Role-based authentication, administrative monitoring and manual clearance audit logs.
- Shared frontend authentication and API connection foundation for all three roles.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic |
| Database | SQLite (`sqlite3`), parameterized SQL |
| Frontend | HTML5, CSS3, vanilla JavaScript (ES modules), native Fetch API |
| UI styling | Bootstrap 5 recommended for the unified interface; final styling to be agreed by the team |
| Integration | HTTPX, REST/JSON, CSV, XML, `defusedxml` |
| Security | PBKDF2-HMAC-SHA256, opaque expiring bearer tokens, Fernet, HMAC-SHA256, RBAC |
| Emerging technologies | Signed QR clearance slips (`qrcode` / Pillow); mobile-friendly PWA (planned) |
| Automation | Python scripts, Windows Task Scheduler or cron |
| Testing | pytest, FastAPI TestClient, browser integration tests |
| Collaboration | Git, GitHub, feature branches and pull requests |

## System architecture

```mermaid
flowchart TD
    R[Registrar REST API / JSON] --> I[Integration services and mappers]
    H[Nager.Date holidays API] --> I
    L[Library XML + signed manifest] --> A[Scheduled drop-folder automation]
    C[Accounting CSV + signed manifest] --> A
    A --> I
    I --> S[Business services and repositories]
    S <--> D[(SQLite database)]
    F[Unified web application] <--> API[FastAPI REST API]
    API --> RB[Authentication and role / office authorization]
    RB --> S
    U[Student view] --> F
    O[Staff view] --> F
    M[Admin view] --> F
```

All clients communicate through the Hub REST API. The frontend never accesses SQLite, external office files or signing keys directly. FastAPI is the authoritative source for clearance rules, permissions and deadlines. Student Affairs records are maintained through the authenticated staff interface rather than an external importer.

## Role-based access

| Operation | Student | Staff | Admin |
| --- | --- | --- | --- |
| Log in, view own account, log out | Yes | Yes | Yes |
| View current clearance deadline | Yes | Yes | Yes |
| View own student profile and clearance | Yes | — | — |
| Generate own QR clearance slip | Yes | — | — |
| View student masterlist | — | Yes | — |
| Inspect or update office clearance | — | Assigned office only | — |
| Verify clearance slips | — | Yes | Yes |
| Download clearance reports | — | Registrar only | Yes |
| Synchronize Registrar records | — | — | Yes |
| Create clearance periods | — | — | Yes |
| View import, rejection and audit histories | — | — | Yes |

The table describes existing backend permissions, not the completion status of every frontend screen. There is one login page; the role and office are obtained from the authenticated account, not selected by the user. Frontend route guards control navigation, while backend authorization protects the data and operations.

## Project structure

The following layout reflects the Tutorial 13.2 consolidation. New frontend paths apply once the consolidation is implemented and merged into the working branch.

```text
DNSC-eClearance-Hub/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point and routers
│   │   ├── config.py            # Environment configuration
│   │   ├── database.py          # SQLite schema and transactions
│   │   ├── schemas.py           # Request and data validation
│   │   ├── routers/             # REST endpoints
│   │   ├── services/            # Business rules
│   │   ├── repositories/        # Database operations
│   │   ├── integrations/        # Registrar and holidays clients
│   │   ├── mappers/             # Source-to-common-schema mapping
│   │   ├── importers/           # CSV, XML and import pipeline
│   │   ├── security/            # Authentication, signing, encryption
│   │   └── utils/               # Validation, masking and dates
│   ├── automation/             # Scheduled imports and HOLD summaries
│   ├── mock_sources/           # Fictional Registrar, XML and CSV sources
│   ├── scripts/                # Setup, seed, import and database utilities
│   ├── tests/                  # Automated backend tests
│   ├── data/                   # Private local database and files (ignored)
│   ├── logs/                   # Private local automation logs (ignored)
│   ├── .env                    # Local configuration and secrets (ignored)
│   ├── .env.example            # Configuration template
│   └── requirements.txt
├── frontend/
│   ├── index.html              # Application entry point
│   ├── login.html              # Centralized login
│   ├── login.js                # Authentication and role redirects
│   ├── forbidden.html          # Access-denied view
│   ├── api-test.html           # Temporary development test page
│   ├── shared/
│   │   ├── config.js           # API base URL and token key
│   │   ├── api.js              # Shared HTTP client
│   │   ├── auth.js             # Authentication and session management
│   │   ├── navigation.js       # Role routing and page guards
│   │   └── dashboard.js        # Initial shared dashboard controller
│   ├── services/
│   │   └── student.js          # Student API operations
│   └── pages/
│       ├── student/
│       │   └── dashboard.html
│       ├── staff/
│       │   └── dashboard.html
│       └── admin/
│           └── dashboard.html
├── docs/
│   ├── api_specification.md
│   └── data_mapping.md
├── .gitignore
└── README.md
```

Staff and Admin JavaScript API services, shared styling, complete role pages, `manifest.json` and `sw.js` will be added in subsequent stages. Ignored local files and directories are generated during setup and may not exist immediately after cloning.

## 1. Getting started

### Prerequisites

Install Git, Python 3.11 or newer (a version compatible with the pinned backend dependencies), and a code editor such as VS Code.

```bash
git --version
python --version
```

On macOS/Linux, use `python3` where necessary.

### Clone the repository

```bash
git clone https://github.com/TipTopMaestro/DNSC-eClearance-Hub.git
cd DNSC-eClearance-Hub
git switch develop
git pull --ff-only origin develop
code .
```

If `code .` is unavailable, open the folder manually. For a private repository, authenticate with a GitHub account that has been granted access.

### Update an existing checkout

From the repository root:

```bash
git status
git switch develop
git pull --ff-only origin develop
```

Commit or safely stash unfinished work before switching branches. If a fast-forward pull fails, coordinate with the project lead; do not force-push or discard other contributors' work. Reinstall dependencies when `requirements.txt` changes. Keep your own local `.env` and database.

## 2. Set up the backend

Each contributor can run an independent backend and seeded SQLite database. No shared password, real student records or separate database server is needed.

### Create a virtual environment and install dependencies

**Windows (PowerShell)** — from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
cd backend
python -m pip install -r requirements.txt
```

**macOS / Linux** — from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
cd backend
python -m pip install -r requirements.txt
```

If PowerShell prevents activation, use Command Prompt (`.venv\Scripts\activate.bat` from the repository root) or invoke the virtual environment's Python executable directly. Do not disable system-wide security settings.

### Configure the environment

From `backend/`, copy the provided template **only if `.env` does not already exist**:

**Windows (PowerShell)**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
cp .env.example .env
```

Review these local settings in `backend/.env`. Preserve other settings from the provided template.

```dotenv
APP_NAME=DNSC e-Clearance Hub
DATABASE_PATH=data/clearance.db
REGISTRAR_API_URL=http://127.0.0.1:9000
HOLIDAYS_API_URL=https://date.nager.at/api/v3
CLEARANCE_WORKING_DAYS=10
TOKEN_EXPIRY_MINUTES=30
FRONTEND_ORIGINS=http://127.0.0.1:5500,http://localhost:5500
EXCHANGE_KEY_LIBRARY=
EXCHANGE_KEY_ACCOUNTING=
SLIP_SIGNING_KEY=
FERNET_KEY=
```

Generate unique local development keys:

```bash
python -m scripts.generate_keys
```

Copy the generated values into their corresponding four empty fields. Never commit or share your `.env`. Do not regenerate a Fernet key for an existing database containing encrypted records, because those records may become unreadable. Changing signing keys also invalidates previously signed material.

### Seed development data

From `backend/` with the virtual environment activated:

```bash
python -m scripts.seed_students
python -m scripts.seed_users
```

The scripts create fictional students, a demonstration clearance period, sample clearance records and development accounts. Note the seeded clearance period ID, usually `1` on a fresh database. The account script prompts for passwords of 12–128 characters.

| Username | Role | Office / student |
| --- | --- | --- |
| `student01` | STUDENT | 2023-0104 |
| `library01` | STAFF | LIBRARY |
| `accounting01` | STAFF | ACCOUNTING |
| `registrar01` | STAFF | REGISTRAR |
| `affairs01` | STAFF | STUDENT_AFFAIRS |
| `admin01` | ADMIN | Administration |

Use the passwords you entered locally. Do not reseed every time you start the server: student seeding can overwrite demonstration clearance statuses, and existing usernames are skipped rather than having their passwords reset.

## 3. Run the application locally

Open separate terminals from the repository root.

### Terminal 1 — FastAPI backend

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
python -m uvicorn app.main:app --reload
```

**macOS / Linux**

```bash
source .venv/bin/activate
cd backend
python -m uvicorn app.main:app --reload
```

The backend initializes missing SQLite tables at startup. Run backend Python commands from `backend/` so relative configuration and database paths resolve correctly.

### Terminal 2 — Unified web frontend

From the repository root:

```bash
python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Alternatively, configure VS Code Live Server to serve only `frontend/` on port 5500. Never serve the entire repository. Do not open HTML pages using `file://`; native JavaScript modules and browser API requests should run over HTTP.

### Terminal 3 — Mock Registrar API

Required when testing Registrar synchronization, not for ordinary seeded login or clearance requests.

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
python -m uvicorn mock_sources.registrar_api:app --port 9000 --reload
```

**macOS / Linux**

```bash
source .venv/bin/activate
cd backend
python -m uvicorn mock_sources.registrar_api:app --port 9000 --reload
```

The holiday integration uses Nager.Date; live clearance-period creation requires access to the configured holidays API unless a suitable cached result is available.

### Local URLs

| Service | URL |
| --- | --- |
| Unified application | http://127.0.0.1:5500/ |
| Login | http://127.0.0.1:5500/login.html |
| Student dashboard | http://127.0.0.1:5500/pages/student/dashboard.html |
| Staff dashboard | http://127.0.0.1:5500/pages/staff/dashboard.html |
| Admin dashboard | http://127.0.0.1:5500/pages/admin/dashboard.html |
| Temporary API test | http://127.0.0.1:5500/api-test.html |
| Backend | http://127.0.0.1:8000/ |
| Backend health | http://127.0.0.1:8000/health |
| Swagger UI | http://127.0.0.1:8000/docs |
| OpenAPI specification | http://127.0.0.1:8000/openapi.json |
| Mock Registrar | http://127.0.0.1:9000/docs |

Frontend URLs above apply to the unified layout. On a checkout before Tutorial 13.2, the temporary test page is `/student-hub/api-test.html` and the unified login/dashboard pages are not yet available. Use `127.0.0.1` consistently; it refers to your own computer, not another contributor's server.

Press `Ctrl+C` in each terminal to stop the corresponding server.

## 4. Authentication and frontend development

Login is centralized. The shared authentication module submits credentials, stores the returned bearer token in `sessionStorage`, and retrieves the authenticated account through `/auth/me`. Role-based routing sends the user to the appropriate dashboard. Protected pages validate their session and required role before retrieving private data.

| Module | Responsibility |
| --- | --- |
| `shared/config.js` | Central API base URL and token storage key |
| `shared/api.js` | Fetch requests, JSON serialization, bearer headers and error handling |
| `shared/auth.js` | Login, logout, authenticated account and role checks |
| `shared/navigation.js` | Login/dashboard redirects and frontend role guards |
| `shared/dashboard.js` | Shared initial dashboard behavior |
| `services/student.js` | Student profile, current period, clearance and slip requests |

Do not create separate API clients for individual pages. Add reusable service functions for Staff and Admin in the next API foundation stage. The current client parses JSON responses; report-download support for CSV and XML needs a Blob/file-response extension before the reports UI is implemented.

Example from a JavaScript module in `frontend/pages/student/`:

```javascript
import { protectPage } from "../../shared/navigation.js";
import {
    getStudentProfile,
    getCurrentPeriod,
    getMyClearance
} from "../../services/student.js";

async function loadDashboard() {
    const user = await protectPage("STUDENT");
    if (!user) return;

    const [student, period] = await Promise.all([
        getStudentProfile(),
        getCurrentPeriod()
    ]);
    const clearance = await getMyClearance(period.period_id);

    return { student, period, clearance };
}
```

Call this function from the page controller and handle errors with `try/catch`. Use the returned `overall_status`, office statuses and deadline values rather than recalculating business rules. Do not hardcode a period ID in the final UI. Handle HTTP 404 from `/deadlines/current` when no period has started, and show a clear message if slip issuance returns HTTP 409 because clearance is incomplete.

## 5. REST API reference

Base URL: `http://127.0.0.1:8000/api/v1`

The backend defines 18 business API endpoints, in addition to `GET /` and `GET /health`. All role-restricted routes require a valid bearer token.

| Method | Endpoint (relative to base URL) | Access | Success |
| --- | --- | --- | --- |
| POST | `/auth/login` | Public | 200 |
| GET | `/auth/me` | Authenticated | 200 |
| POST | `/auth/logout` | Authenticated | 200 |
| GET | `/students/me` | STUDENT | 200 |
| GET | `/clearance/me` | STUDENT | 200 |
| GET | `/deadlines/current` | Authenticated | 200 |
| GET | `/staff/students` | STAFF | 200 |
| GET | `/staff/clearance/{student_id}` | STAFF | 200 |
| PATCH | `/staff/clearance/{student_id}` | STAFF | 200 |
| POST | `/admin/sync/registrar` | ADMIN | 200 |
| GET | `/admin/sync/registrar/{sync_id}/rejections` | ADMIN | 200 |
| POST | `/admin/periods` | ADMIN | 201 |
| GET | `/admin/imports` | ADMIN | 200 |
| GET | `/admin/rejections` | ADMIN | 200 |
| GET | `/admin/audit` | ADMIN | 200 |
| GET | `/reports/clearance` | ADMIN / Registrar STAFF | 200 |
| POST | `/slips` | STUDENT | 201 |
| POST | `/slips/verify` | STAFF / ADMIN | 200 |

### Request conventions

- Login accepts a JSON object containing `username` and `password`. The response contains `access_token`, `token_type` and `expires_in`.
- Protected requests use `Authorization: Bearer <access_token>`.
- Clearance GET/PATCH routes and the report endpoint require a positive integer `period_id` query parameter.
- Staff updates accept `status` (`CLEARED` or `HOLD`) and `reason`. A HOLD requires a nonempty reason; CLEARED requires a null or omitted reason. The office is derived from the authenticated account.
- Administrative history and Registrar rejection endpoints accept `limit` (1–100, default 100) and `offset` (nonnegative, default 0).
- Report downloads accept `format=csv`, `json` or `xml` (default `csv`). Responses include `Content-Disposition` for the filename.
- Slip issuance accepts a JSON body with positive integer `period_id`. Verification accepts `token` and returns `valid: true` or `valid: false`; an invalid slip can still produce HTTP 200 for an authorized verification request.

Use [API specification](docs/api_specification.md), [data mapping specification](docs/data_mapping.md) and the running Swagger UI for detailed contracts. To test a protected endpoint in Swagger, log in, copy the `access_token`, select **Authorize**, and paste the raw token without adding a second `Bearer` prefix.

## 6. Automated office imports

Library and Accounting source files must be accompanied by their HMAC-signed manifests. Prepare complete batches in `backend/data/staging/`, then move each completed batch directory into `backend/data/drop/` on the same filesystem.

```text
backend/data/drop/
├── accounting-batch-001/
│   ├── accounting.csv
│   └── manifest.json
└── library-batch-001/
    ├── library.xml
    └── manifest.json
```

For local testing with fictional data, generate a new signed Accounting batch from `backend/` (PowerShell):

```powershell
$batch = "accounting-" + [guid]::NewGuid().ToString()
New-Item -ItemType Directory -Force -Path "data/staging/$batch", "data/drop"
Copy-Item mock_sources/accounting.csv "data/staging/$batch/accounting.csv"
python -m scripts.sign_import "data/staging/$batch/accounting.csv" ACCOUNTING 1 "data/staging/$batch/manifest.json"
if ($LASTEXITCODE -eq 0) {
    Move-Item "data/staging/$batch" "data/drop/$batch"
}
```

Replace `1` with the correct clearance period ID. For Library, use `mock_sources/library.xml`, filename `library.xml` and office `LIBRARY`. The XML declaration, if included, must be at the beginning of the document. In real exchange workflows the sending office signs the batch; never re-sign untrusted incoming files merely to bypass failed verification.

Run the processor from `backend/`:

```bash
python -m automation.process_drop
```

| Location (relative to `backend/`) | Purpose |
| --- | --- |
| `data/drop/` | Incoming complete signed batches |
| `data/archive/` | Successfully imported batches |
| `data/rejected/` | Invalid or rejected batches |
| `data/reports/` | Daily masked HOLD summaries |
| `logs/automation.log` | Timestamped import activity |

Valid records within an accepted batch are imported; rejected records are logged. Temporary processing failures remain in the drop folder for retry. Batch replay and tampering are rejected by the secure import service. If a file is corrected after signing, generate a new signed batch rather than reuse the previous manifest.

### Schedule daily execution

Use Windows Task Scheduler (or cron on Linux) with the virtual environment's Python executable, arguments `-m automation.process_drop`, and the absolute `backend/` directory as the working directory. Choose an appropriate time after office exports are available and prevent overlapping runs. Verify execution using the log, archive directory and daily HOLD summary. Scheduling is configured locally and must be tested separately.

## 7. Team responsibilities and Git workflow

The project retains one backend and one unified frontend, with separate role-specific page directories to support parallel development. The backend/integration lead maintains API contracts and shared technical foundations. The following frontend work allocation is proposed for team agreement.

| Contributor | Implementation ownership | Suggested branch |
| --- | --- | --- |
| Backend / integration lead | Backend, shared API services, security, integration and code review | `feature/backend-api` |
| Member 1 | Shared layout, centralized login UI, navigation and styling | `feature/shared-ui` |
| Member 2 | Student dashboard, clearance, profile and slip interface | `feature/student-views` |
| Member 3 | Staff views, sign-offs, holds, Student Affairs and QR verification | `feature/staff-views` |
| Member 4 | Admin views, reports and monitoring | `feature/admin-views` |

Coordinate PWA integration and frontend QA across the team. These implementation assignments do not replace the official IT312 roles: Project Lead/Solution Architect, API Developer, Data Integration Engineer, Security Engineer and Frontend/QA Developer. Assign formal ownership of the corresponding deliverables and ensure each member commits their own code.

### Branching convention

Use `develop` as the shared integration branch, `feature/*` for individual work, and `main` for reviewed stable milestones. Confirm the convention with the project lead before merging.

Create a feature branch from the latest development branch:

```bash
git switch develop
git pull --ff-only origin develop
git switch -c feature/student-views
```

If your branch already exists, switch to it instead. Work only on assigned files; coordinate before changing shared modules or backend contracts.

### Commit and push your work

```bash
git status
git add frontend/pages/student/
git diff --cached
git commit -m "feat: implement student clearance views"
git push -u origin feature/student-views
```

Adjust paths and branch names for your assignment. Only stage intended files. Subsequent pushes on the same branch can use `git push`.

Open a pull request from your feature branch into `develop` for review. Do not push directly to `main` or overwrite other contributors' changes.

### Keep a feature branch synchronized

With your own work committed and your feature branch checked out:

```bash
git fetch origin
git merge origin/develop
```

Resolve conflicts with the relevant file owners, test your changes and push the updated branch. Never force-push shared branches.

## 8. Testing and local database utilities

From `backend/` with the virtual environment activated and local test configuration available:

```bash
python -m pytest tests/ --collect-only -q
python -m pytest tests/ -v
python -m scripts.check_database
python -m scripts.check_clearance
```

The backend tests cover authentication, authorization, clearance calculation, source mapping, imports, external APIs, deadlines, automation, reports and signed slips. The client fixture uses temporary SQLite databases. Collect actual execution results for the final test evidence; test files alone do not prove that tests pass.

### Frontend integration checks

Use fictional seeded accounts to verify:

- Centralized login routes STUDENT, STAFF and ADMIN to their correct dashboards.
- All four staff accounts share the Staff dashboard and show the assigned office.
- Unauthorized role pages redirect to the access-denied view; restricted API requests independently return HTTP 403.
- Missing or expired sessions redirect to login, and logout removes the local session.
- Student profile, deadlines and clearance work through the relocated API test page.
- QR issuance is rejected while on HOLD and succeeds when all required offices are cleared.
- Invalid, expired or revoked slips fail verification; new holds invalidate verification while unresolved.
- Server connection errors are displayed without exposing internal details.

Extend these checks to staff/admin workflows, all report formats and PWA behavior as their interfaces are completed. Record expected and actual results in the final test evidence (at least 20 cases for the group project).

### Reset the local database (optional and destructive)

Only use this utility to intentionally erase a development database. Stop the backend and database viewers first; back up data you need to retain.

```bash
python -m scripts.reset_db
```

Type `RESET` when prompted, then recreate the fictional records:

```bash
python -m scripts.seed_students
python -m scripts.seed_users
```

Never reset a real student database. Keep existing environment settings and encryption keys unless deliberately performing a separate key-rotation process.

## 9. Security and development guidelines

- Never commit `.env`, secret keys, passwords, access tokens, local databases, private import files, reports or logs.
- Use fictional data for development and demonstrations. Treat clearance and audit records as private.
- All UI data must come from the Hub REST API. Never connect the browser directly to SQLite.
- Reuse the existing API/authentication modules. Do not expose exchange, signing or encryption keys to JavaScript.
- Store only the current access token in `sessionStorage`; do not store credentials or log tokens. Browser-accessible tokens remain vulnerable to XSS.
- Render untrusted data using `textContent` rather than unsafe `innerHTML`.
- Enforce roles, student ownership and office permissions on the backend, independently of frontend guards.
- Preserve signed-manifest verification and replay checks; use parameterized SQL and allow-list validation.
- Mask identifiers in public/posted reports and retain appropriate audit evidence.
- When adding the PWA, cache public static assets only; exclude authenticated API responses, tokens and private clearance slips.
- Use HTTPS when deployed. Local HTTP servers are for development only.

## 10. Troubleshooting

| Problem | What to check |
| --- | --- |
| `ModuleNotFoundError: app` | Run backend commands from `backend/`. |
| Missing dependency | Activate `.venv` and install `requirements.txt`. |
| Missing environment variable | Check `backend/.env` and the four generated keys. |
| `no such table` / empty database | Check working directory and `DATABASE_PATH`; initialize/seed local data. |
| HTTP 401 | Check credentials or log in again if the session expired. |
| HTTP 403 | Check the authenticated role and assigned office. |
| HTTP 404 from current deadline | No clearance period has started, or the API URL is incorrect. |
| HTTP 409 on slip issuance | Resolve all outstanding office holds before issuing a slip. |
| HTTP 422 | Check request schemas, required parameters and numeric period IDs. |
| HTTP 429 | Login rate limit reached; retry after the throttle window expires. |
| CORS / `Failed to fetch` | Check both servers, `API_BASE_URL`, and `FRONTEND_ORIGINS`. |
| Frontend page or module not found | Check the unified directory structure, relative imports and static server root. |
| Registrar sync fails | Start the mock Registrar API and check `REGISTRAR_API_URL`. |
| Malformed or unsafe Library XML | Validate XML syntax; remove leading blank lines before an XML declaration and sign the corrected file again. |
| Report download produces a JSON error | The current shared client is JSON-oriented; file-response support is planned. |
| Git divergence or conflicts | Preserve your changes and coordinate with the project lead. |

## 11. Development roadmap

| Stage | Scope | Status |
| --- | --- | --- |
| Tutorials 1–12 | Backend foundations, integrations, security, reporting and signed slips | Implementation present in previously inspected `develop`; regression testing required |
| Tutorial 13.1 | Shared frontend API and authentication modules | Implementation present |
| Tutorial 13.2 | Unified frontend, centralized login and role-based routing | Current stage |
| Tutorial 13.3 | Staff/Admin API services, shared period operations and report downloads | Next |
| Tutorial 13.4 | Complete role interfaces and team handoff | Planned |
| Tutorial 13.5 | Mobile-friendly PWA and QR verification interface | Planned |
| Tutorial 14 | Security/compliance review, end-to-end tests, final documentation and evaluation | Planned |

Remaining academic deliverables include the solution design document, architecture and data-flow diagrams, emerging technology justification, test evidence, user guide and evaluation appendices. The group project requires 30 external raters: 15 students from other IT312 sets, 3 instructors and 12 students from other year levels and institutes, each with the required signed rating sheet and photo.

Before the final demo, verify scheduled automation, review audit coverage for automated clearance updates, and test all role workflows and security cases. Deployment status is outside the scope of this development README.

## Repository

[TipTopMaestro/DNSC-eClearance-Hub](https://github.com/TipTopMaestro/DNSC-eClearance-Hub) · [Development branch](https://github.com/TipTopMaestro/DNSC-eClearance-Hub/tree/develop)

**Course:** IT312 — Integrative Programming and Technologies  
**Institution:** Davao del Norte State College  
**Project:** DNSC e-Clearance Hub

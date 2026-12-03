# Frontend architecture

The Student, Staff, and Admin portals use native ES modules with one HTML
document per route. Run a static server from the frontend directory and start
the backend separately using the README. Subdirectory hosting works when the
frontend directory is served as a unit and the API origin is configured and
allowed by the backend.

```text
frontend/
  index.html, login.html, login.js, forbidden.html, offline.html, api-test.html
  manifest.json, sw.js
  assets/
    css/             theme, base, layout, components, responsive
    icons/           PWA icons
    vendor/          jsQR and its license
  components/
    layout/          portal-shell, header, sidebar, page-heading
    dialogs/         logout-dialog
    ui/              status, progress, table, pagination
  core/              api, auth, config, navigation, portal, page-state, pwa
  features/
    clearance/       clearance-summary
    reports/         report-download
    verification/    verify-slip, qr-scanner
  pages/
    student/         HTML routes, controllers, student-page
    staff/           HTML routes, controllers, staff-page
    admin/           HTML routes, controllers, admin-page
  services/          admin, common, report, staff, student
  utils/             dom, format
```

```mermaid
flowchart LR
    Pages[HTML routes and page controllers] --> Core[Core session and navigation]
    Pages --> Features[Clearance, reporting, and verification]
    Pages --> Services[REST services]
    Core --> Layout[Portal components]
    Features --> Layout
    Features --> Services
    Features --> Utilities[DOM and formatting utilities]
    Services --> Http[Core HTTP client]
    Core --> Http
    Http --> API[FastAPI backend]
```

## Add a protected page

1. Copy a page from the intended role and keep its role attribute, hidden
   dashboard, session status, and login fallback. Place the shared header and
   sidebar markers around the main content and the account marker inside the
   heading section. Keep the title, page actions, and forms in HTML.
2. Load a sibling module. Call the role helper to wait for the shared session
   promise before fetching private data. Staff can pass a report-only or
   import-only requirement to the Staff helper. The server authorizes every
   protected request.
3. Add the route to the role configuration in `components/layout/sidebar.js`.
   The sidebar matches the page pathname, controls the mobile menu, and reveals
   restricted links after the signed-in office is known.
4. Render outside data through DOM operations such as `textContent`. Place
   reusable visual behavior in components. Pass callbacks for page-specific
   feedback and keep HTTP requests out of visual components.

The portal mounts synchronously before controllers run. It then validates the
Bearer token stored in session storage using the account endpoint. The
protected content becomes visible after role validation. Logout confirmation
invokes core authentication, clears the local token, and redirects on success.

## Add a service or reuse a workflow

Put endpoint wrappers in the appropriate services module. Use the core client
for JSON, binary uploads, and file downloads. Keep DOM references in the page or
feature that owns them. Both verification pages call the same verification
feature and both report pages call the same download feature. The wrappers
supply each role's initialization and feedback callbacks. The Staff binary
import workflow is specific to its page and uses the Staff service.

## CSS and offline behavior

All routes load `assets/css/theme.css`, the entry point for tokens and
stylesheet imports. Use base rules for document-wide defaults, layout rules for
the shell and page arrangement, component rules for controls and cards, and
responsive rules for breakpoints, reduced motion, and printing.

The PWA module resolves the service worker relative to the frontend root. Login
and the portal shell supply their own installation button mount point. The
worker precaches the public offline page, manifest, icons, and stylesheets.
Protected navigation uses the network with a public offline fallback. The
worker resolves the fallback stylesheet from its registration scope, so
navigating offline to a nested route keeps the shell styled and lets the
user retry the original URL. API
responses, reports, uploads, and QR data stay outside the cache. Update the
allowlist and cache version together when approved assets change.

## Verify locally

- Run the backend suite from `backend/` with `python -m pytest tests/ -v`.
- Serve `frontend/` over HTTP. Sign in with fictional accounts for all roles.
  Check the active sidebar link, mobile toggle, logout cancellation and
  confirmation, and each Staff office's import and report visibility. Directly
  open a restricted page with an unauthorized account and confirm denial.
- Import fictional Library XML and Accounting CSV files with the associated
  Staff accounts. Check rejected rows and provenance in the Admin logs.
- Verify one valid and one invalid slip on each verification page. With a
  camera, confirm that scanning a supported token fills the input and waits for
  verification. Cancel scanning and leave the page to check camera cleanup.
- Try Admin and Registrar report downloads in CSV, JSON, and XML. Use a
  historical period ID as well as the default current period.
- In a browser that supports installation, install from login or a portal
  header. Use DevTools to go offline and navigate to a portal route. Confirm
  the public fallback and inspect Cache Storage for only the approved assets.
  Go online and confirm normal navigation resumes.

### Refactor verification

The backend regression suite passed 195 cases on Windows with Python 3.14.
Pytest reported one existing TestClient dependency deprecation warning.

Headless Chromium served the frontend under a subdirectory and exercised all
17 protected routes with fictional API responses. Checks covered the four Staff
office menus, responsive navigation, role and office denial, logout, manual
verification, report requests, both binary import forms, audit pagination,
the public cache allowlist, and styled offline fallback with online recovery.
Static checks linked 49 JavaScript modules without cycles and validated 22
HTML pages and their local resources.

A physical camera, native PWA installation, and full browser journeys against
a running backend still require the manual checks above.

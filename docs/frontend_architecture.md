# Frontend architecture

The frontend is a static, vanilla JavaScript multi-page application. Native ES
modules provide application behavior; Tailwind CSS 4 is compiled locally into
the stylesheet served by the application view pages. No JavaScript framework,
bundler, or runtime Node server is required.

## Directory structure

```text
frontend/
  index.html, login.html, forbidden.html, offline.html, api-test.html
  manifest.json, sw.js
  package.json, package-lock.json
  assets/
    css/ input.css, output.css
    icons/ PWA icons
    vendor/ jsQR.js and license
  config/ navigation.js
  components/
    dialogs/ logout-dialog.js
    layout/ portal-shell.js, header.js, sidebar.js, page-heading.js
    ui/ icon.js, status.js, progress.js, table.js, pagination.js
  core/ api.js, auth.js, config.js, navigation.js, portal.js, page-state.js, pwa.js
  features/
    clearance/ clearance-summary.js
    reports/ report-download.js
    verification/ verify-slip.js, qr-scanner.js
  pages/
    auth/ login.js
    student/ HTML routes and js/ controllers
    staff/ HTML routes and js/ controllers
    admin/ HTML routes and js/ controllers
  services/ admin.js, common.js, report.js, staff.js, student.js
  utils/ dom.js, format.js
```

`api-test.html` is a development smoke-test page, not part of the role portals.
It uses the shared stylesheet and is kept for checking authenticated API
connectivity with fictional development accounts.

## Architecture and responsibilities

```mermaid
flowchart LR
    Pages[Role HTML routes and page controllers] --> Core[Session, API, routing and PWA]
    Pages --> Components[Reusable UI components]
    Pages --> Features[Clearance, reports and verification]
    Features --> Components
    Features --> Services[REST endpoint wrappers]
    Pages --> Services
    Core --> Services
    Services --> Http[Core API client]
    Http --> API[FastAPI backend]
    Config[Role navigation configuration] --> Components
```

- **Pages** own route markup and page-specific initialization. Each role keeps
  its HTML routes at their existing URLs and stores controllers in `js/`.
- **Components** render shared layout and UI. They do not make API requests or
  decide business permissions.
- **Core** owns authenticated requests, role guards, session state, portal
  initialization, navigation behavior, and PWA lifecycle.
- **Configuration** holds declarative role navigation. The sidebar applies
  active-route state and office-specific visibility.
- **Features** coordinate reusable workflows such as QR verification,
  reporting, and student clearance summaries.
- **Services** wrap backend endpoints and remain independent of page DOM.
- **Utilities** contain small formatting and DOM helpers.

FastAPI remains authoritative for role and office authorization. Hiding a link
in the frontend is a usability measure, not an access-control boundary.

The shared portal shell uses a collapsible desktop sidebar. Its preference is
stored in `localStorage` under `dnsc-e-clearance-sidebar-collapsed`. At widths
below 1024px, navigation becomes an off-canvas drawer with a backdrop, focus
containment, Escape/link dismissal, and scroll locking. The desktop collapse
control appears in the header immediately before the title. Role navigation
entries declare their static SVG icon in `config/navigation.js`; route and office
access rules remain unchanged. The header account disclosure uses identity fields
returned by `/api/v1/auth/me`, and the Student dashboard adds the profile name
from `/api/v1/students/me` when available. It retains the shared logout
confirmation. Protected pages fit the viewport without document scrolling;
the main workspace is the keyboard-focusable scroll region when page content
exceeds the available height. The clearance-slip print stylesheet restores
normal document flow.

## Add a protected page

1. Add the HTML route in the intended role directory. Keep its `data-role`,
   `#dashboard[hidden]`, `#message`, `#loginLink`, and the portal header,
   sidebar, and account markers. Link `../../assets/css/output.css`.
2. Add a controller under the role's `js/` directory and reference it from the
   HTML document, for example:

   ```html
   <script type="module" src="./js/students.js"></script>
   ```

3. Compose the role helper, service, and UI components. For staff pages,
   `startPage` awaits shared portal authentication before calling the page
   loader:

   ```js
   import { getStudents } from "../../../services/staff.js";
   import { startPage, setText } from "./staff-page.js";

   startPage(async () => {
       const students = await getStudents();
       setText("studentCount", students.length);
   });
   ```

4. Add its link to `ROLE_NAVIGATION` in `config/navigation.js`. Preserve
   restricted navigation metadata where applicable.
5. Use DOM APIs such as `textContent` for response data, then run `npm run
   build` from `frontend/`.

Student and Admin controllers follow the corresponding
`student-page.js` and `admin-page.js` initialization helpers.

## Reuse and extend components

Use `components/layout/portal-shell.js` to mount the header, sidebar, and
account heading before a page controller queries generated elements. Use
`components/ui/status.js`, `progress.js`, `table.js`, and `pagination.js`
rather than duplicating their rendering behavior.

Tables use a labeled, keyboard-scrollable `.table-scroll` region around the
shared `.hub-table` styles. Use `renderTableState` for loading, empty, and
error rows, and `createHistoryPager` for paginated histories; keep API values
rendered through safe DOM APIs and do not infer totals the backend does not
provide.
Shared table headers and card heading spacing are defined centrally so they
remain consistent across role portals and standalone pages.

To add a backend endpoint, put a small wrapper in the appropriate service:

```js
import { apiRequest } from "../core/api.js";

export function getExample() {
    return apiRequest("/example");
}
```

The API client attaches the bearer token and reports HTTP failures through the
existing error contract. Keep business-specific orchestration in a feature when
multiple pages use it; keep a single-page workflow in its page controller.
Verification and report pages already share their workflows across Staff and
Admin.

## Tailwind design system

`assets/css/input.css` imports Tailwind and declares the DNSC semantic tokens
with Tailwind v4's CSS-first `@theme` syntax. The current palette uses primary
`#147352`, dark `#105E44`, deeper green `#0D503B`, neutral background `#F5F7F6`,
white surfaces, and restrained semantic status colors. The desktop rail is
248px expanded and 76px collapsed from 1024px up; narrower screens use a
320px-maximum mobile drawer. It also registers the HTML and
JavaScript source trees so classes in generated components and controllers are
discovered. The portal shell uses a deep-green navigation rail, a white top
bar, a soft neutral canvas, and rounded elevated cards. Repeated controls and
layout patterns use Tailwind utilities in the component layer; custom CSS is
retained for print, camera presentation, native dialogs, and responsive
behaviors that need explicit selectors.

Shared page gutters, card padding, heading spacing, and form spacing scale with
the viewport. Standalone buttons have consistent margins, buttons following
explanatory text get additional separation, and button groups use shared gaps
without extra per-button margins.
Two-column form and summary layouts collapse before their fields become cramped;
prefer these shared layout classes over page-specific spacing overrides.

Use semantic tokens such as `bg-primary`, `text-muted`, `border-border`, and
`rounded-hub`. Prefer complete class names or explicit class maps in
JavaScript; do not construct partial utility names dynamically. The
`[hidden]` rule is intentionally retained with `!important` so display
utilities cannot reveal protected or inactive content.

The compiled `assets/css/output.css` is checked in so the application runs
from a basic static HTTP server without Node.js. Do not edit that generated
file directly; edit `input.css` and rebuild.

```powershell
cd frontend
npm ci
npm run dev
# In a separate terminal, from the repository root:
python -m http.server 5500 --bind 127.0.0.1 --directory frontend
# For a minified production stylesheet:
npm run build
```

`npm run dev` watches CSS and source files only; it does not start a web server.

## Authentication and security

Login is served at the unchanged `/login.html` route and its controller is
`pages/auth/login.js`. A successful login stores the access token in
`sessionStorage`; protected pages remain hidden until `/auth/me` confirms the
role. Expired sessions return to login and unauthorized roles go to the
forbidden page. Logout uses the shared confirmation dialog and clears the
local token through the core auth module.

Render API and user values with `textContent`, input values, or other safe DOM
APIs. The only `innerHTML` templates are static application markup. Never put
secrets, student records, API responses, signed tokens, or uploads in local
storage or the service-worker cache.

## PWA and offline behavior

`core/pwa.js` resolves the worker from the frontend root, preserving scope when
the application is hosted below a path prefix. `sw.js` uses a versioned,
explicit public-asset allowlist containing the offline page, manifest, compiled
stylesheet, and public icons. Navigation is network-first and uses the public
offline page as a fallback. Authenticated API responses, reports, uploads,
student data, and QR tokens are never cached. Increment the cache version when
the allowlist or compiled stylesheet changes.

## Development and verification

Run the backend, Tailwind watcher, static frontend server, and Mock Registrar
in separate terminals as required by the workflow in `README.md`. Do not open
HTML files through `file://`; ES modules and service workers require HTTP.

Useful checks:

```powershell
cd frontend
npm ci
npm run build
Get-ChildItem -Recurse -Filter *.js | ForEach-Object { node --check $_.FullName }
cd ..
.\.venv\Scripts\python.exe -m pytest backend\tests -v
git diff --check
```

Browser verification should cover login and protected routes for all roles,
office-specific sidebar visibility, refresh/loading/error states, uploads,
manual and camera slip verification, reports, logout confirmation, responsive
layouts (320, 375, 768, 1024, and 1440 pixels), install controls, and offline
fallback. Camera hardware and native PWA installation require a compatible
physical browser/device.

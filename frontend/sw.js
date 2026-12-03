
const CACHE_PREFIX = "dnsc-hub-static-";
const CACHE_NAME = `${CACHE_PREFIX}v3`;

const SCOPE_URL = new URL(self.registration.scope);

const OFFLINE_URL = new URL(
    "./offline.html",
    SCOPE_URL
).href;
const THEME_URL = new URL("./assets/css/theme.css", SCOPE_URL).href;


// Only explicitly approved public assets are cached.
const STATIC_ASSETS = [
    "./offline.html",
    "./manifest.json",
    "./assets/css/theme.css",
    "./assets/css/base.css",
    "./assets/css/layout.css",
    "./assets/css/components.css",
    "./assets/css/responsive.css",
    "./assets/icons/icon-192.png",
    "./assets/icons/icon-512.png"
].map(path => new URL(path, SCOPE_URL).href);

const ALLOWED_ASSETS = new Set(STATIC_ASSETS);


// Install the service worker.
self.addEventListener("install", event => {
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache => {
            return cache.addAll(
                STATIC_ASSETS.map(url => {
                    return new Request(url, {
                        cache: "reload",
                        credentials: "omit",
                        redirect: "error"
                    });
                })
            );
        })
    );
});


// Remove obsolete versions of our own cache.
self.addEventListener("activate", event => {
    event.waitUntil(
        (async () => {
            const names = await caches.keys();

            await Promise.all(
                names
                    .filter(name =>
                        name.startsWith(CACHE_PREFIX) &&
                        name !== CACHE_NAME
                    )
                    .map(name => caches.delete(name))
            );

            await self.clients.claim();
        })()
    );
});


// Network-first navigation with a public offline fallback.
async function handleNavigation(request) {
    try {
        return await fetch(request, {
            cache: "no-store"
        });
    } catch {
        const cache = await caches.open(CACHE_NAME);

        const fallback = await cache.match(
            OFFLINE_URL
        );

        if (!fallback) return Response.error();

        // A fallback navigation keeps the requested URL. Resolve the public
        // stylesheet from the worker scope so nested routes use the cache.
        const html = (await fallback.text()).replace(
            'href="./assets/css/theme.css"',
            () => 'href="' + THEME_URL.replaceAll("&", "&amp;").replaceAll('"', "&quot;") + '"'
        );
        return new Response(html, {
            headers: { "Content-Type": "text/html; charset=utf-8" }
        });
    }
}


// Only approved static assets may use a cached fallback.
async function handleStaticAsset(request) {
    try {
        return await fetch(request);
    } catch {
        const cache = await caches.open(CACHE_NAME);

        const cached = await cache.match(request);

        return cached || Response.error();
    }
}


self.addEventListener("fetch", event => {
    const request = event.request;
    const url = new URL(request.url);

    // Never intercept non-GET requests.
    if (request.method !== "GET") {
        return;
    }

    // Never intercept another origin.
    if (url.origin !== SCOPE_URL.origin) {
        return;
    }

    // Never intercept outside our application scope.
    if (!url.pathname.startsWith(SCOPE_URL.pathname)) {
        return;
    }

    // Never cache or substitute authenticated requests.
    if (request.headers.has("Authorization")) {
        return;
    }

    // Never intercept API endpoints.
    if (/(^|\/)api(?:\/|$)/.test(url.pathname)) {
        return;
    }

    // HTML navigation is network-only with an offline fallback.
    if (request.mode === "navigate") {
        event.respondWith(
            handleNavigation(request)
        );

        return;
    }

    // Only allowlisted static resources use the cache.
    if (ALLOWED_ASSETS.has(url.href)) {
        event.respondWith(
            handleStaticAsset(request)
        );
    }

    // Everything else follows normal browser behavior.
});

// Match the actual HTML route, not a fragment or a user-supplied role.
for (const link of document.querySelectorAll(".sidebar-nav a[href]")) {
    const destination = new URL(link.href);
    if (destination.origin === window.location.origin &&
        destination.pathname === window.location.pathname) {
        link.setAttribute("aria-current", "page");
    } else {
        link.removeAttribute("aria-current");
    }
}

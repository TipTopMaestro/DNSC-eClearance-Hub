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

for (const navigation of document.querySelectorAll(".sidebar-nav")) {
    const sidebar = navigation.closest(".app-sidebar");
    if (!sidebar) continue;

    if (!navigation.id) {
        navigation.id = "portalNavigation";
    }

    const toggle = document.createElement("button");
    toggle.className = "btn btn-outline sidebar-toggle";
    toggle.type = "button";
    toggle.textContent = "Menu";
    toggle.setAttribute("aria-label", "Toggle portal navigation");
    toggle.setAttribute("aria-controls", navigation.id);
    toggle.setAttribute("aria-expanded", "false");
    sidebar.insertBefore(toggle, navigation);

    const mobileViewport = window.matchMedia("(max-width: 900px)");

    function updateNavigation() {
        if (mobileViewport.matches) {
            toggle.hidden = false;
            navigation.hidden = toggle.getAttribute("aria-expanded") !== "true";
        } else {
            toggle.hidden = true;
            toggle.setAttribute("aria-expanded", "false");
            toggle.textContent = "Menu";
            navigation.hidden = false;
        }
    }

    toggle.addEventListener("click", () => {
        const expanded = toggle.getAttribute("aria-expanded") !== "true";
        toggle.setAttribute("aria-expanded", String(expanded));
        toggle.textContent = expanded ? "Close menu" : "Menu";
        navigation.hidden = !expanded;
    });

    for (const link of navigation.querySelectorAll("a[href]")) {
        link.addEventListener("click", () => {
            if (!mobileViewport.matches) return;
            toggle.setAttribute("aria-expanded", "false");
            toggle.textContent = "Menu";
            navigation.hidden = true;
        });
    }

    mobileViewport.addEventListener("change", updateNavigation);
    updateNavigation();
}

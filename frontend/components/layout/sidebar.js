import { ROLE_NAVIGATION } from "../../config/navigation.js";
import { createIcon } from "../ui/icon.js";

const COLLAPSED_STORAGE_KEY = "dnsc-e-clearance-sidebar-collapsed";

export function createSidebar(role) {
    if (!Object.prototype.hasOwnProperty.call(ROLE_NAVIGATION, role)) {
        throw new Error("Unsupported portal role.");
    }

    const navigation = document.createElement("nav");
    navigation.className = "sidebar-nav";
    navigation.id = "portalNavigation";
    navigation.setAttribute("aria-label", role + " navigation");

    const label = document.createElement("p");
    label.className = "sidebar-label";
    label.textContent = role + " PORTAL";
    navigation.append(label);

    for (const item of ROLE_NAVIGATION[role]) {
        const link = document.createElement("a");
        const linkLabel = document.createElement("span");

        link.className = "sidebar-link";
        link.href = item.path;
        link.title = item.label;
        link.setAttribute("aria-label", item.label);
        linkLabel.className = "sidebar-link-label";
        linkLabel.textContent = item.label;
        link.append(createIcon(item.icon), linkLabel);

        if (item.restriction) {
            link.setAttribute(item.restriction, "");
            link.hidden = true;
        }

        const destination = new URL(link.href);
        if (destination.origin === window.location.origin &&
            destination.pathname === window.location.pathname) {
            link.setAttribute("aria-current", "page");
        }

        navigation.append(link);
    }

    const topbar = document.createElement("div");
    topbar.className = "sidebar-topbar";
    topbar.append(createBrand(), createCollapseToggle(), createCloseToggle());

    const fragment = document.createDocumentFragment();
    fragment.append(topbar, navigation);
    return fragment;
}

export function bindSidebarNavigation(shell) {
    const sidebar = shell.querySelector(".app-sidebar");
    const navigation = shell.querySelector(".sidebar-nav");
    const mobileToggle = shell.querySelector(".header-menu-toggle");
    const collapseToggle = shell.querySelector(".sidebar-collapse-toggle");
    const closeToggle = shell.querySelector(".sidebar-close");
    const mobileViewport = window.matchMedia("(max-width: 1023px)");
    const backdrop = document.createElement("button");

    if (!sidebar || !navigation || !mobileToggle || !collapseToggle || !closeToggle) {
        throw new Error("Portal navigation controls are missing.");
    }

    sidebar.id = "portalSidebar";
    mobileToggle.setAttribute("aria-controls", sidebar.id);
    collapseToggle.setAttribute("aria-controls", sidebar.id);
    closeToggle.setAttribute("aria-controls", sidebar.id);

    backdrop.className = "sidebar-backdrop";
    backdrop.type = "button";
    backdrop.setAttribute("aria-label", "Close navigation");
    backdrop.hidden = true;
    shell.prepend(backdrop);

    let collapsed = readCollapsedPreference();
    let drawerOpen = false;

    function setCollapsed(value) {
        collapsed = value;
        try {
            window.localStorage.setItem(COLLAPSED_STORAGE_KEY, String(value));
        } catch (error) {
            console.warn("Could not save the sidebar preference.", error);
        }
        applyViewport();
    }

    function closeDrawer(restoreFocus) {
        if (!drawerOpen) return;

        drawerOpen = false;
        shell.classList.remove("mobile-nav-open");
        document.documentElement.classList.remove("navigation-drawer-open");
        document.body.classList.remove("navigation-drawer-open");
        backdrop.hidden = true;
        sidebar.removeAttribute("role");
        sidebar.removeAttribute("aria-modal");
        sidebar.removeAttribute("aria-label");
        mobileToggle.setAttribute("aria-expanded", "false");
        mobileToggle.setAttribute("aria-label", "Open navigation");
        mobileToggle.replaceChildren(createIcon("menu"));

        if (restoreFocus && !mobileToggle.hidden) {
            mobileToggle.focus();
        }
    }

    function openDrawer() {
        if (!mobileViewport.matches || drawerOpen) return;

        drawerOpen = true;
        shell.classList.add("mobile-nav-open");
        document.documentElement.classList.add("navigation-drawer-open");
        document.body.classList.add("navigation-drawer-open");
        backdrop.hidden = false;
        sidebar.setAttribute("role", "dialog");
        sidebar.setAttribute("aria-modal", "true");
        sidebar.setAttribute("aria-label", "Portal navigation");
        mobileToggle.setAttribute("aria-expanded", "true");
        mobileToggle.setAttribute("aria-label", "Close navigation");
        mobileToggle.replaceChildren(createIcon("close"));
        closeToggle.focus();
    }

    function applyViewport() {
        if (mobileViewport.matches) {
            shell.classList.remove("sidebar-collapsed");
            mobileToggle.hidden = false;
            collapseToggle.hidden = true;
        } else {
            closeDrawer(false);
            mobileToggle.hidden = true;
            collapseToggle.hidden = false;
            shell.classList.toggle("sidebar-collapsed", collapsed);
        }

        collapseToggle.setAttribute("aria-expanded", String(!collapsed));
        collapseToggle.setAttribute(
            "aria-label",
            collapsed ? "Expand sidebar" : "Collapse sidebar"
        );
        collapseToggle.title = collapsed ? "Expand sidebar" : "Collapse sidebar";
        collapseToggle.replaceChildren(
            createIcon(collapsed ? "chevron-right" : "chevron-left")
        );
    }

    mobileToggle.addEventListener("click", () => {
        if (drawerOpen) {
            closeDrawer(true);
        } else {
            openDrawer();
        }
    });

    collapseToggle.addEventListener("click", () => {
        setCollapsed(!collapsed);
    });

    closeToggle.addEventListener("click", () => closeDrawer(true));
    backdrop.addEventListener("click", () => closeDrawer(true));

    for (const link of navigation.querySelectorAll("a[href]")) {
        link.addEventListener("click", () => closeDrawer(false));
    }

    document.addEventListener("keydown", (event) => {
        if (!drawerOpen) return;

        if (event.key === "Escape") {
            closeDrawer(true);
            return;
        }

        if (event.key !== "Tab") return;
        const focusable = Array.from(
            sidebar.querySelectorAll('button:not([hidden]):not(:disabled), a[href]:not([hidden])')
        ).filter((element) => element.getClientRects().length > 0);

        if (!focusable.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];

        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    });

    if (typeof mobileViewport.addEventListener === "function") {
        mobileViewport.addEventListener("change", applyViewport);
    } else {
        mobileViewport.addListener(applyViewport);
    }

    applyViewport();
}

export function updateOfficeNavigation(office) {
    const canImport = office === "LIBRARY" || office === "ACCOUNTING";
    for (const link of document.querySelectorAll("[data-import-only]")) {
        link.hidden = !canImport;
    }
    for (const link of document.querySelectorAll("[data-registrar-only]")) {
        link.hidden = office !== "REGISTRAR";
    }
}

function createBrand() {
    const brand = document.createElement("div");
    brand.className = "sidebar-brand";

    const mark = document.createElement("img");
    mark.src = new URL("../../assets/icons/icon-192.png", import.meta.url).href;
    mark.alt = "";
    mark.width = 40;
    mark.height = 40;

    const name = document.createElement("p");
    name.className = "sidebar-brand-name";
    name.append(document.createTextNode("DNSC"));

    const subtitle = document.createElement("span");
    subtitle.textContent = "e-Clearance Hub";
    name.append(subtitle);
    brand.append(mark, name);
    return brand;
}

function createCollapseToggle() {
    const toggle = document.createElement("button");
    toggle.className = "btn btn-outline sidebar-control sidebar-collapse-toggle";
    toggle.type = "button";
    toggle.setAttribute("aria-expanded", "true");
    toggle.replaceChildren(createIcon("chevron-left"));
    return toggle;
}

function createCloseToggle() {
    const toggle = document.createElement("button");
    toggle.className = "btn btn-outline sidebar-control sidebar-close";
    toggle.type = "button";
    toggle.setAttribute("aria-label", "Close navigation");
    toggle.replaceChildren(createIcon("close"));
    return toggle;
}

function readCollapsedPreference() {
    try {
        return window.localStorage.getItem(COLLAPSED_STORAGE_KEY) === "true";
    } catch (error) {
        console.warn("Could not read the sidebar preference.", error);
        return false;
    }
}

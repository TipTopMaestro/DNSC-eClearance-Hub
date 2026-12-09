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
        navigation.append(createNavigationLink(item, "sidebar-link", item.label, "sidebar-link-label"));
    }

    const topbar = document.createElement("div");
    topbar.className = "sidebar-topbar";
    topbar.append(createBrand());
    if (role === "ADMIN") topbar.append(createCloseToggle());

    const fragment = document.createDocumentFragment();
    fragment.append(topbar, navigation);
    return fragment;
}

function createNavigationLink(item, className, label, labelClass) {
    const link = document.createElement("a");
    const linkLabel = document.createElement("span");

    link.className = className;
    link.href = item.path;
    link.title = item.label;
    link.setAttribute("aria-label", label);
    if (labelClass) linkLabel.className = labelClass;
    linkLabel.textContent = label;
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

    return link;
}

export function createBottomNavigation(role) {
    const navigation = document.createElement("nav");
    navigation.className = "bottom-navigation";
    navigation.setAttribute("aria-label", "Portal navigation");

    const tabs = document.createElement("div");
    tabs.className = "bottom-nav-tabs";
    for (const item of ROLE_NAVIGATION[role]) {
        tabs.append(createNavigationLink(item, "bottom-nav-tab", item.mobileLabel ?? item.label));
    }
    navigation.append(tabs);
    return navigation;
}

export function bindSidebarNavigation(shell) {
    const sidebar = shell.querySelector(".app-sidebar");
    const collapseToggle = shell.querySelector(".sidebar-collapse-toggle");

    if (!sidebar || !collapseToggle) {
        throw new Error("Portal navigation controls are missing.");
    }

    sidebar.id = "portalSidebar";
    collapseToggle.setAttribute("aria-controls", sidebar.id);

    const mobileViewport = window.matchMedia("(max-width: 1023px)");
    const mobileToggle = shell.querySelector(".header-menu-toggle");
    const closeDrawer = mobileToggle && bindMobileDrawer(shell, sidebar, mobileToggle, mobileViewport);
    let collapsed = readCollapsedPreference();

    function applyViewport() {
        const mobile = mobileViewport.matches;
        shell.classList.toggle("sidebar-collapsed", !mobile && collapsed);
        collapseToggle.hidden = mobile;
        if (mobileToggle) {
            mobileToggle.hidden = !mobile;
            if (!mobile) closeDrawer(false);
        }

        const label = collapsed ? "Expand sidebar" : "Collapse sidebar";
        collapseToggle.setAttribute("aria-expanded", String(!collapsed));
        collapseToggle.setAttribute("aria-label", label);
        collapseToggle.title = label;
        collapseToggle.replaceChildren(createIcon(collapsed ? "chevron-right" : "chevron-left"));
    }

    collapseToggle.addEventListener("click", () => {
        collapsed = !collapsed;
        applyViewport();
        try {
            window.localStorage.setItem(COLLAPSED_STORAGE_KEY, String(collapsed));
        } catch (error) {
            console.warn("Could not save the sidebar preference.", error);
        }
    });

    if (typeof mobileViewport.addEventListener === "function") {
        mobileViewport.addEventListener("change", applyViewport);
    } else {
        mobileViewport.addListener(applyViewport);
    }
    applyViewport();
}

function bindMobileDrawer(shell, sidebar, mobileToggle, mobileViewport) {
    const navigation = sidebar.querySelector(".sidebar-nav");
    const closeToggle = sidebar.querySelector(".sidebar-close");
    if (!navigation || !closeToggle) {
        throw new Error("Portal drawer controls are missing.");
    }

    mobileToggle.setAttribute("aria-controls", sidebar.id);
    closeToggle.setAttribute("aria-controls", sidebar.id);

    const backdrop = document.createElement("button");
    backdrop.className = "sidebar-backdrop";
    backdrop.type = "button";
    backdrop.setAttribute("aria-label", "Close navigation");
    backdrop.hidden = true;
    shell.prepend(backdrop);

    let drawerOpen = false;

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

    mobileToggle.addEventListener("click", () => {
        if (drawerOpen) closeDrawer(true);
        else openDrawer();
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

    return closeDrawer;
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
    mark.src = new URL("../../assets/icons/eClearance-Hub-logo.png", import.meta.url).href;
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

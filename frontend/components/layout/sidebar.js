
import { ROLE_NAVIGATION } from "../../config/navigation.js";


export function createSidebar(role) {
    if (!Object.prototype.hasOwnProperty.call(ROLE_NAVIGATION, role)) {
        throw new Error("Unsupported portal role.");
    }

    const navigation = document.createElement("nav");

    navigation.className = "sidebar-nav";

    navigation.setAttribute(
        "aria-label",
        role + " navigation"
    );

    const label = document.createElement("p");

    label.className = "sidebar-label";
    label.textContent = role + " PORTAL";

    navigation.append(label);

    for (const item of ROLE_NAVIGATION[role]) {
        const link = document.createElement("a");

        link.className = "sidebar-link";
        link.href = item.path;
        link.textContent = item.label;

        // Restricted links remain hidden until
        // the authenticated office is verified.
        if (item.restriction) {
            link.setAttribute(
                item.restriction,
                ""
            );

            link.hidden = true;
        }

        const destination = new URL(link.href);
        if (destination.origin === window.location.origin &&
            destination.pathname === window.location.pathname) {
            link.setAttribute("aria-current", "page");
        } else {
            link.removeAttribute("aria-current");
        }

        navigation.append(link);
    }

    const logout = document.createElement("button");

    logout.id = "logoutBtn";
    logout.type = "button";

    logout.className =
        "btn btn-outline sidebar-logout";

    logout.textContent = "Logout";

    const fragment = document.createDocumentFragment();

    const toggle = createMenuToggle(navigation);
    fragment.append(createBrand(), toggle, navigation, logout);

    return fragment;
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
    name.textContent = "DNSC";

    const subtitle = document.createElement("span");
    subtitle.textContent = "e-Clearance Hub";
    name.append(subtitle);

    brand.append(mark, name);
    return brand;
}

function createMenuToggle(navigation) {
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

    if (typeof mobileViewport.addEventListener === "function") {
        mobileViewport.addEventListener("change", updateNavigation);
    } else {
        mobileViewport.addListener(updateNavigation);
    }
    updateNavigation();
    return toggle;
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


const NAVIGATION = {
    STUDENT: [
        {
            label: "Dashboard",
            path: "./dashboard.html"
        },
        {
            label: "My Clearance & Deadline",
            path: "./clearance.html"
        },
        {
            label: "Clearance Slip",
            path: "./slip.html"
        }
    ],

    STAFF: [
        {
            label: "Dashboard",
            path: "./dashboard.html"
        },
        {
            label: "Students",
            path: "./students.html"
        },
        {
            label: "Manage Clearance",
            path: "./clearance.html"
        },
        {
            label: "Import Records",
            path: "./imports.html",
            restriction: "data-import-only"
        },
        {
            label: "Verify Slip",
            path: "./verify.html"
        },
        {
            label: "Reports",
            path: "./reports.html",
            restriction: "data-registrar-only"
        }
    ],

    ADMIN: [
        {
            label: "Dashboard",
            path: "./dashboard.html"
        },
        {
            label: "Registrar Sync",
            path: "./registrar.html"
        },
        {
            label: "Clearance Periods",
            path: "./periods.html"
        },
        {
            label: "Import History",
            path: "./imports.html"
        },
        {
            label: "Rejection Logs",
            path: "./rejections.html"
        },
        {
            label: "Audit Logs",
            path: "./audit.html"
        },
        {
            label: "Reports",
            path: "./reports.html"
        },
        {
            label: "Verify Slip",
            path: "./verify.html"
        }
    ]
};


export function createSidebar(role) {
    if (!Object.hasOwn(NAVIGATION, role)) {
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

    for (const item of NAVIGATION[role]) {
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
    fragment.append(toggle, navigation, logout);

    return fragment;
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

    mobileViewport.addEventListener("change", updateNavigation);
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

import { createIcon } from "../ui/icon.js";

const PORTAL_LABELS = {
    STUDENT: "Student Portal",
    STAFF: "Staff Portal",
    ADMIN: "Administrator Portal"
};

const ROLE_LABELS = {
    STUDENT: "Student",
    STAFF: "Staff",
    ADMIN: "Administrator"
};

export function createHeader(role) {
    const container = document.createElement("div");
    container.className = "header-content shell-header";

    const start = document.createElement("div");
    start.className = "header-start";

    if (role === "ADMIN") {
        const menuToggle = document.createElement("button");
        menuToggle.className = "btn btn-outline header-menu-toggle";
        menuToggle.type = "button";
        menuToggle.setAttribute("aria-label", "Open navigation");
        menuToggle.setAttribute("aria-expanded", "false");
        menuToggle.append(createIcon("menu"));
        start.append(menuToggle);
    }

    const collapseToggle = document.createElement("button");
    collapseToggle.className = "btn btn-outline sidebar-control sidebar-collapse-toggle";
    collapseToggle.type = "button";
    collapseToggle.setAttribute("aria-expanded", "true");
    collapseToggle.append(createIcon("chevron-left"));

    const title = document.createElement("h1");
    title.className = "app-title";
    title.textContent = "DNSC e-Clearance Hub";
    start.append(collapseToggle, title);

    const actions = document.createElement("div");
    actions.className = "header-actions";

    const label = document.createElement("span");
    label.className = "portal-label";
    label.textContent = PORTAL_LABELS[role];
    actions.append(label, createProfileControl(role));

    container.append(start, actions);
    return container;
}

export function updateHeaderProfile(user) {
    const header = document.querySelector("[data-portal-header]");
    if (!header) {
        throw new Error("Portal account controls are missing.");
    }

    const username = typeof user.username === "string" ? user.username.trim() : "";
    const displayName = typeof user.full_name === "string" && user.full_name.trim()
        ? user.full_name.trim()
        : username || "Account";
    const roleLabel = ROLE_LABELS[user.role] || "Account";
    const details = [];

    if (typeof user.office === "string" && user.office) {
        details.push("Office: " + user.office);
    }
    if (typeof user.student_id === "string" && user.student_id) {
        details.push("Student ID: " + user.student_id);
    }

    for (const element of header.querySelectorAll("[data-profile-name]")) {
        element.textContent = displayName;
    }
    for (const element of header.querySelectorAll("[data-profile-role]")) {
        element.textContent = roleLabel;
    }
    for (const element of header.querySelectorAll("[data-profile-details]")) {
        element.textContent = details.join(" | ");
    }
    for (const element of header.querySelectorAll("[data-profile-avatar]")) {
        element.textContent = getInitials(displayName);
    }

    const trigger = header.querySelector(".profile-trigger");
    if (!trigger) {
        throw new Error("Portal profile control is missing.");
    }
    trigger.setAttribute("aria-label", "Open account menu for " + displayName);
}

function createProfileControl(role) {
    const control = document.createElement("div");
    control.className = "profile-control";

    const trigger = document.createElement("button");
    trigger.className = "profile-trigger";
    trigger.type = "button";
    trigger.setAttribute("aria-label", "Open account menu");
    trigger.setAttribute("aria-expanded", "false");
    trigger.setAttribute("aria-controls", "profileMenu");

    const avatar = document.createElement("span");
    avatar.className = "profile-avatar";
    avatar.setAttribute("aria-hidden", "true");
    avatar.dataset.profileAvatar = "";
    avatar.textContent = "U";

    const triggerText = document.createElement("span");
    triggerText.className = "profile-trigger-text";

    const name = document.createElement("span");
    name.className = "profile-trigger-name";
    name.dataset.profileName = "";
    name.textContent = "Account";

    const userRole = document.createElement("span");
    userRole.className = "profile-trigger-role";
    userRole.dataset.profileRole = "";
    userRole.textContent = ROLE_LABELS[role] || "Account";
    triggerText.append(name, userRole);
    trigger.append(avatar, triggerText, createIcon("chevron-down"));

    const menu = document.createElement("div");
    menu.className = "profile-menu";
    menu.id = "profileMenu";
    menu.hidden = true;

    const identity = document.createElement("div");
    identity.className = "profile-menu-identity";

    const menuAvatar = document.createElement("span");
    menuAvatar.className = "profile-avatar";
    menuAvatar.setAttribute("aria-hidden", "true");
    menuAvatar.dataset.profileAvatar = "";
    menuAvatar.textContent = "U";

    const identityText = document.createElement("span");
    identityText.className = "profile-menu-text";

    const menuName = document.createElement("strong");
    menuName.dataset.profileName = "";
    menuName.textContent = "Account";

    const menuRole = document.createElement("span");
    menuRole.dataset.profileRole = "";
    menuRole.textContent = ROLE_LABELS[role] || "Account";

    const details = document.createElement("small");
    details.dataset.profileDetails = "";
    identityText.append(menuName, menuRole, details);
    identity.append(menuAvatar, identityText);

    const logout = document.createElement("button");
    logout.id = "logoutBtn";
    logout.type = "button";
    logout.className = "btn profile-logout";
    logout.append(createIcon("logout"), document.createTextNode("Log out"));

    menu.append(identity, logout);
    control.append(trigger, menu);

    trigger.addEventListener("click", () => {
        const expanded = trigger.getAttribute("aria-expanded") !== "true";
        trigger.setAttribute("aria-expanded", String(expanded));
        menu.hidden = !expanded;
    });

    document.addEventListener("click", (event) => {
        if (control.contains(event.target)) return;
        trigger.setAttribute("aria-expanded", "false");
        menu.hidden = true;
    });

    document.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || menu.hidden) return;
        trigger.setAttribute("aria-expanded", "false");
        menu.hidden = true;
        trigger.focus();
    });

    return control;
}

function getInitials(name) {
    const parts = name.split(/[\s._-]+/).filter(Boolean);
    if (parts.length > 1) {
        return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
    }
    return parts[0] ? parts[0].slice(0, 2).toUpperCase() : "U";
}

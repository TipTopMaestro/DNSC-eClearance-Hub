const PORTAL_LABELS = {
    STUDENT: "Student Portal",
    STAFF: "Staff Portal",
    ADMIN: "Administrator Portal"
};


export function createHeader(role) {
    const container = document.createElement("div");

    container.className =
        "header-content shell-header";

    const title = document.createElement("h1");

    title.className = "app-title";
    title.textContent = "DNSC e-Clearance Hub";

    const label = document.createElement("span");

    label.className = "portal-label";
    label.textContent = PORTAL_LABELS[role];

    container.append(title, label);

    return container;
}

import { createAccountHeading } from "./page-heading.js";

import { createHeader } from "./header.js";

import {
    bindSidebarNavigation,
    createBottomNavigation,
    createSidebar
} from "./sidebar.js";


export function mountPortalShell() {
    const role = document.body.dataset.role;

    const header = document.querySelector(
        "[data-portal-header]"
    );

    const sidebar = document.querySelector(
        "[data-portal-sidebar]"
    );

    const account = document.querySelector("[data-portal-account]");
    const shell = document.querySelector("#dashboard");

    if (header?.dataset.mounted === "true") return;

    if (!header || !sidebar || !account || !shell) {
        throw new Error(
            "Portal layout is incomplete."
        );
    }

    if (
        !["STUDENT", "STAFF", "ADMIN"]
            .includes(role)
    ) {
        throw new Error(
            "Invalid portal role."
        );
    }

    const pageContent = shell.querySelector(".shell-content");
    if (!pageContent) {
        throw new Error("Portal page content is missing.");
    }
    pageContent.tabIndex = 0;

    header.replaceChildren(
        createHeader(role)
    );

    sidebar.replaceChildren(
        createSidebar(role)
    );

    if (role !== "ADMIN") shell.append(createBottomNavigation(role));
    bindSidebarNavigation(shell);

    account.replaceWith(createAccountHeading(role));

    header.dataset.mounted = "true";
}

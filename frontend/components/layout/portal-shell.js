import { createAccountHeading } from "./page-heading.js";

import { createHeader } from "./header.js";

import { createSidebar } from "./sidebar.js";


export function mountPortalShell() {
    const role = document.body.dataset.role;

    const header = document.querySelector(
        "[data-portal-header]"
    );

    const sidebar = document.querySelector(
        "[data-portal-sidebar]"
    );

    const account = document.querySelector("[data-portal-account]");

    if (header?.dataset.mounted === "true") return;

    if (!header || !sidebar || !account) {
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

    header.replaceChildren(
        createHeader(role)
    );

    sidebar.replaceChildren(
        createSidebar(role)
    );

    account.replaceWith(createAccountHeading(role));

    header.dataset.mounted = "true";
}

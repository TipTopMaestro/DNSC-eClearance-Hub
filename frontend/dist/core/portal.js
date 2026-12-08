import { mountInstallButton } from "./pwa.js";
import { updateOfficeNavigation } from "../components/layout/sidebar.js";
import { updateHeaderProfile } from "../components/layout/header.js";
import { bindLogoutDialog } from "../components/dialogs/logout-dialog.js";
import {
    mountPortalShell
} from "../components/layout/portal-shell.js";
import { logout } from "./auth.js";

import {
    protectPage,
    redirectToLogin
} from "./navigation.js";

const requiredRole = document.body.dataset.role;

const content = document.querySelector("#dashboard");
const message = document.querySelector("#message");
const loginLink = document.querySelector("#loginLink");

export function finishPortalLoading() {
    document.body.classList.remove("portal-loading");
    document.body.classList.add("portal-status-hidden");
    message.textContent = "";
}

function showPortalStatus(text) {
    document.body.classList.remove("portal-loading", "portal-status-hidden");
    message.textContent = text;
}

async function initializePortal() {
    try {
        mountPortalShell();
        mountInstallButton(document.querySelector("[data-portal-header] .header-actions"));
        bindPortalLogout(document.querySelector("#logoutBtn"));
    } catch (error) {
        console.error("Portal layout initialization failed.", error);
        showPortalStatus("The portal could not load. Reload this page to try again.");
        return;
    }

    message.textContent = "Checking your session...";
    try {
        const user = await protectPage(requiredRole);

        if (!user) {
            return;
        }

        updateHeaderProfile(user);
        document.querySelector("#username").textContent = user.username;
        document.querySelector("#role").textContent = user.role;

        if (user.office) {
            document.querySelector("#office").textContent = user.office;
            document.querySelector("#officeInfo").hidden = false;
        }

        if (user.role === "STAFF") updateOfficeNavigation(user.office);

        message.textContent = "Loading page content...";
        content.hidden = false;

        return user;

    } catch (error) {
        showPortalStatus(error.message + " Reload this page to try again.");
    }
}


function bindPortalLogout(logoutBtn) {
    bindLogoutDialog(logoutBtn, async () => {
        logoutBtn.disabled = true;

        content.hidden = true;
        message.textContent = "Logging out...";

        try {
            await logout();

            redirectToLogin();

        } catch {
            showPortalStatus("Local session cleared. Server logout could not be confirmed.");

            loginLink.hidden = false;
            return false;
        }
    });
}


window.addEventListener("pageshow", (event) => {
    if (event.persisted) {
        window.location.reload();
    }
});


export const dashboardReady = initializePortal();

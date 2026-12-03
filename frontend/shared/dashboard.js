
import { logout } from "./auth.js";

import {
    protectPage,
    redirectToLogin
} from "./navigation.js";


const requiredRole = document.body.dataset.role;

const content = document.querySelector("#dashboard");
const message = document.querySelector("#message");
const username = document.querySelector("#username");
const role = document.querySelector("#role");
const office = document.querySelector("#office");
const officeInfo = document.querySelector("#officeInfo");
const logoutBtn = document.querySelector("#logoutBtn");
const loginLink = document.querySelector("#loginLink");

const logoutDialog = document.createElement("dialog");
logoutDialog.className = "logout-dialog";
logoutDialog.setAttribute("aria-labelledby", "logoutDialogTitle");
logoutDialog.innerHTML = `
    <div class="logout-dialog-content">
        <div class="logout-dialog-icon" aria-hidden="true">!</div>
        <h2 id="logoutDialogTitle">Log out?</h2>
        <p class="muted">Are you sure you want to end your session?</p>
        <div class="logout-dialog-actions">
            <button class="btn btn-outline" type="button" data-cancel-logout>Stay signed in</button>
            <button class="btn btn-danger" type="button" data-confirm-logout>Log out</button>
        </div>
    </div>
`;
document.body.append(logoutDialog);

const cancelLogoutBtn = logoutDialog.querySelector("[data-cancel-logout]");
const confirmLogoutBtn = logoutDialog.querySelector("[data-confirm-logout]");


async function initializeDashboard() {
    message.textContent = "Checking your session...";

    try {
        const user = await protectPage(requiredRole);

        if (!user) {
            return;
        }

        username.textContent = user.username;
        role.textContent = user.role;

        if (user.office) {
            office.textContent = user.office;
            officeInfo.hidden = false;
        }

        message.textContent = "";
        content.hidden = false;

        return user;

    } catch (error) {
        message.textContent = error.message;
    }
}


logoutBtn.addEventListener("click", () => {
    logoutDialog.showModal();
});

cancelLogoutBtn.addEventListener("click", () => {
    logoutDialog.close();
});

logoutDialog.addEventListener("keydown", event => {
    if (event.key === "Escape") {
        event.preventDefault();
        logoutDialog.close();
    }
});

confirmLogoutBtn.addEventListener("click", async () => {
    logoutDialog.close();
    logoutBtn.disabled = true;

    content.hidden = true;
    message.textContent = "Logging out...";

    try {
        await logout();

        redirectToLogin();

    } catch {
        message.textContent =
            "Local session cleared. Server logout could not be confirmed.";

        loginLink.hidden = false;
    }
});


window.addEventListener("pageshow", (event) => {
    if (event.persisted) {
        window.location.reload();
    }
});


export const dashboardReady = initializeDashboard();

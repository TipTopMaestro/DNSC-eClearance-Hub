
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


logoutBtn.addEventListener("click", async () => {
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

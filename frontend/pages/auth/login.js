
import {
    login,
    getCurrentUser,
    isAuthenticated
} from "../../core/auth.js";
import { clearToken } from "../../core/api.js";

import {
    redirectToDashboard
} from "../../core/navigation.js";


const form = document.querySelector("#loginForm");
const button = document.querySelector("#loginBtn");
const message = document.querySelector("#message");

const username = document.querySelector("#username");
const password = document.querySelector("#password");


async function initializeLogin() {
    if (!isAuthenticated()) {
        button.disabled = false;
        return;
    }

    message.textContent = "Checking your session...";

    try {
        const user = await getCurrentUser();

        redirectToDashboard(user.role);

    } catch (error) {
        if (error.status === 401) {
            message.textContent =
                "Please log in to continue.";
        } else {
            message.textContent =
                "Unable to verify your session. You can sign in again.";
        }
        button.disabled = false;
    }
}


form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.disabled) return;

    button.disabled = true;
    message.textContent = "Logging in...";

    let credentialsAccepted = false;
    try {
        await login(
            username.value.trim(),
            password.value
        );
        credentialsAccepted = true;

        const user = await getCurrentUser();

        redirectToDashboard(user.role);

    } catch (error) {
        if (credentialsAccepted) {
            clearToken();
            message.textContent =
                "Unable to verify your new session. Please sign in again.";
        } else {
            message.textContent = error.message;
        }
        button.disabled = false;

    } finally {
        password.value = "";
    }
});


initializeLogin();

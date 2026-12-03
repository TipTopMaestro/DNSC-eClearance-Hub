
import {
    login,
    getCurrentUser,
    isAuthenticated
} from "./shared/auth.js";

import {
    redirectToDashboard
} from "./shared/navigation.js";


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

            button.disabled = false;
        } else {
            message.textContent =
                "Unable to verify your session. Reload to retry.";
        }
    }
}


form.addEventListener("submit", async (event) => {
    event.preventDefault();

    button.disabled = true;
    message.textContent = "Logging in...";

    try {
        await login(
            username.value.trim(),
            password.value
        );

        const user = await getCurrentUser();

        redirectToDashboard(user.role);

    } catch (error) {
        if (isAuthenticated()) {
            message.textContent =
                "Unable to verify your session. Reload to retry.";
        } else {
            message.textContent = error.message;
            button.disabled = false;
        }

    } finally {
        password.value = "";
    }
});


initializeLogin();

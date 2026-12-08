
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
const passwordToggle = document.querySelector("#passwordToggle");
const passwordSlash = passwordToggle.querySelector(".login-password-slash");

function setPasswordVisibility(visible) {
    password.type = visible ? "text" : "password";
    passwordToggle.setAttribute("aria-label", visible ? "Hide password" : "Show password");
    passwordSlash.toggleAttribute("hidden", !visible);
}

passwordToggle.addEventListener("click", () => setPasswordVisibility(password.type === "password"));
passwordToggle.disabled = false;

async function initializeLogin() {
    if (!isAuthenticated()) {
        button.disabled = false;
        return;
    }

    document.body.classList.add("login-session-loading");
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
    } finally {
        document.body.classList.remove("login-session-loading");
    }
}


form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.disabled) return;

    button.disabled = true;
    setPasswordVisibility(false);
    passwordToggle.disabled = true;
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
        passwordToggle.disabled = false;
    }
});


initializeLogin();

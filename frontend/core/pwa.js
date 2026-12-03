
let installPrompt = null;

let installContainer;

const installButton = document.createElement("button");

installButton.type = "button";
installButton.className = "btn btn-outline pwa-install";
installButton.textContent = "Install App";
installButton.hidden = true;

export function mountInstallButton(container) {
    if (!container || installContainer === container) return;
    installContainer = container;
    container.append(installButton);
}

mountInstallButton(document.querySelector(".login-card"));


// Display the installation button when supported.
window.addEventListener("beforeinstallprompt", event => {
    if (!installContainer) {
        return;
    }

    event.preventDefault();

    installPrompt = event;
    installButton.hidden = false;
});


// Request installation following a user interaction.
installButton.addEventListener("click", async () => {
    if (!installPrompt) {
        return;
    }

    const prompt = installPrompt;

    installPrompt = null;
    installButton.hidden = true;

    try {
        await prompt.prompt();
        await prompt.userChoice;
    } catch (error) {
        console.warn(
            "Installation prompt unavailable.",
            error
        );
    }
});


// Hide the button once installation succeeds.
window.addEventListener("appinstalled", () => {
    installPrompt = null;
    installButton.hidden = true;
});


// Register the service worker from the frontend root.
async function registerServiceWorker() {
    if (
        !window.isSecureContext ||
        !("serviceWorker" in navigator)
    ) {
        return;
    }

    const appRoot = new URL(
        "../",
        import.meta.url
    );

    const workerUrl = new URL(
        "./sw.js",
        appRoot
    );

    try {
        const registration =
            await navigator.serviceWorker.register(
                workerUrl.href,
                {
                    scope: appRoot.href
                }
            );

        console.info(
            "DNSC Hub service worker registered.",
            registration.scope
        );

    } catch (error) {
        console.warn(
            "Service worker registration failed.",
            error
        );
    }
}

registerServiceWorker();

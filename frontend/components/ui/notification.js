let banner;
let dismissTimer;

function getBanner() {
    if (banner) return banner;

    banner = document.createElement("div");
    banner.className = "notification-banner";
    banner.hidden = true;
    banner.setAttribute("role", "status");
    banner.setAttribute("aria-live", "polite");
    banner.setAttribute("aria-atomic", "true");

    const icon = document.createElement("span");
    icon.className = "notification-banner-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.textContent = "✓";

    const text = document.createElement("span");
    text.className = "notification-banner-text";

    const close = document.createElement("button");
    close.className = "notification-banner-close";
    close.type = "button";
    close.setAttribute("aria-label", "Dismiss notification");
    close.textContent = "×";
    close.addEventListener("click", dismissNotification);

    banner.append(icon, text, close);
    document.body.append(banner);
    return banner;
}

function dismissNotification() {
    if (dismissTimer) window.clearTimeout(dismissTimer);
    dismissTimer = undefined;

    if (banner) {
        banner.classList.remove("is-visible");
        banner.hidden = true;
    }
}

export function showNotification(text) {
    const element = getBanner();
    element.querySelector(".notification-banner-text").textContent = text;
    element.hidden = false;
    window.requestAnimationFrame(() => {
        element.classList.add("is-visible");
    });

    if (dismissTimer) window.clearTimeout(dismissTimer);
    dismissTimer = window.setTimeout(dismissNotification, 5000);
}

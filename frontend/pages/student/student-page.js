import { dashboardReady } from "../../shared/dashboard.js";
import { redirectToLogin, redirectToForbidden } from "../../shared/navigation.js";
import { getMyClearance } from "../../services/student.js";
import { getCurrentPeriod } from "../../services/common.js";

export function setText(id, value) {
    document.getElementById(id).textContent = value ?? "—";
}

export function setStatus(element, status) {
    element.className = "status " + (
        status === "CLEARED" ? "status-cleared" :
        status === "HOLD" ? "status-hold" : "status-neutral"
    );
    element.textContent = status;
}

export function handleError(error, element) {
    if (error.status === 401 || error.status === 403) {
        document.querySelector("#dashboard").hidden = true;
        if (error.status === 401) redirectToLogin();
        else redirectToForbidden();
        return;
    }
    element.textContent = error.message || "Unable to complete the request.";
}

// Only a missing current period is an empty state. Other failures propagate.
export async function loadClearance() {
    let period;
    try {
        period = await getCurrentPeriod();
    } catch (error) {
        if (error.status === 404) return null;
        throw error;
    }

    const clearance = await getMyClearance(period.period_id);
    return { period, clearance };
}

export function renderSummary(clearance) {
    setStatus(document.querySelector("#overallStatus"), clearance.overall_status);
    const offices = clearance.offices;
    const cleared = offices.filter(office => office.status === "CLEARED").length;
    const percentage = offices.length ? Math.round(cleared / offices.length * 100) : 0;
    setText("progressText", cleared + " of " + offices.length + " offices cleared");
    document.querySelector("#progressFill").style.width = percentage + "%";
    document.querySelector("#progressBar").setAttribute("aria-valuenow", String(percentage));
}

export function resetSummary() {
    setStatus(document.querySelector("#overallStatus"), "Unavailable");
    setText("progressText", "Awaiting clearance data");
    document.querySelector("#progressFill").style.width = "0%";
    document.querySelector("#progressBar").setAttribute("aria-valuenow", "0");
}

// Each HTML page must pass the existing STUDENT role guard before loading data.
export async function initializePage(load) {
    const user = await dashboardReady;
    if (!user) return;

    const button = document.querySelector("#refreshBtn");
    const message = document.querySelector("#studentMessage");

    async function refresh() {
        button.disabled = true;
        message.textContent = "Loading...";
        try {
            const available = await load();
            message.textContent = available === false
                ? "No clearance period has started."
                : "Information is up to date.";
        } catch (error) {
            handleError(error, message);
        } finally {
            if (!document.querySelector("#dashboard").hidden) button.disabled = false;
        }
    }

    button.addEventListener("click", refresh);
    await refresh();
}

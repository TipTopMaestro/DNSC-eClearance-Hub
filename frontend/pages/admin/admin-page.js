import { dashboardReady } from "../../shared/dashboard.js";
import { redirectToLogin, redirectToForbidden } from "../../shared/navigation.js";
import { getCurrentPeriod } from "../../services/common.js";

export function setText(id, value) {
    document.getElementById(id).textContent = value ?? "—";
}

export function message(text) {
    setText("adminMessage", text);
}

export function isPageVisible() {
    return !document.querySelector("#dashboard").hidden;
}

export function handleError(error, notify = message) {
    if (error.status === 401 || error.status === 403) {
        document.querySelector("#dashboard").hidden = true;
        if (error.status === 401) redirectToLogin();
        else redirectToForbidden();
        return;
    }
    notify(error.message || "Unable to complete the request.");
}

export async function currentPeriod() {
    try {
        return await getCurrentPeriod();
    } catch (error) {
        if (error.status === 404) return null;
        throw error;
    }
}

export function formatDateTime(value) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleString("en-PH", { timeZone: "Asia/Manila" }) + " (PH time)";
}

export function renderRows(id, rows, fields) {
    const body = document.getElementById(id);
    body.replaceChildren();
    for (const record of rows) {
        const row = document.createElement("tr");
        for (const field of fields) {
            const cell = document.createElement("td");
            cell.textContent = field.startsWith("@")
                ? formatDateTime(record[field.slice(1)])
                : record[field] ?? "—";
            row.append(cell);
        }
        body.append(row);
    }
}

export async function startPage(init) {
    const user = await dashboardReady;
    if (!user) return;
    try {
        await init(user);
    } catch (error) {
        handleError(error);
    }
}

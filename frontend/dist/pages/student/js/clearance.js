import { formatDate, formatDaysRemaining } from "../../../utils/format.js";
import {
    initializePage, setText, setStatus, currentPeriod, loadSection, loadClearance, resetSummary, renderSummary
} from "./student-page.js";

const OFFICE_NAMES = {
    REGISTRAR: "Registrar",
    LIBRARY: "Library",
    ACCOUNTING: "Accounting",
    STUDENT_AFFAIRS: "Student Affairs"
};

function renderOffices(offices) {
    const list = document.querySelector("#officeList");
    list.replaceChildren();

    for (const office of offices) {
        const row = document.createElement("li");
        row.className = office.status === "CLEARED"
            ? "office-row office-row-cleared"
            : "office-row office-row-pending";
        const details = document.createElement("div");
        const name = document.createElement("strong");
        const reason = document.createElement("p");
        const status = document.createElement("span");

        name.textContent = OFFICE_NAMES[office.office] ?? office.office;
        reason.textContent = office.reason ?? (
            office.status === "CLEARED" ? "No outstanding obligations." : "Awaiting office clearance."
        );
        setStatus(status, office.status);
        details.append(name, reason);
        row.append(details, status);
        list.appendChild(row);
    }
}

async function loadDeadline() {
    for (const id of ["periodName", "deadline", "daysRemaining"]) setText(id, "—");
    setText("deadlineStatus", "");
    const period = await currentPeriod();
    if (!period) {
        setText("deadlineStatus", "No deadline set.");
        return null;
    }
    setText("periodName", period.name);
    setText("deadline", formatDate(period.deadline));
    setText("daysRemaining", formatDaysRemaining(period.days_remaining));
    setText("deadlineStatus", period.is_open
        ? "Clearance period is open."
        : "Clearance deadline has passed.");
    return period;
}

function showClearanceError(text) {
    setText("progressText", "Clearance progress is unavailable.");
    setText("officeStatus", text);
}

async function loadOfficeClearance(period) {
    resetSummary();
    setText("officeStatus", "");
    document.querySelector("#officeList").replaceChildren();
    const result = await loadClearance(period);
    if (result === undefined) {
        showClearanceError("Office status is unavailable until the period can be loaded.");
        return;
    }
    if (result === null) {
        setText("progressText", "Progress will appear when a period starts.");
        setText("officeStatus", "Office statuses will appear when a period starts.");
        return false;
    }

    const { clearance } = result;
    renderSummary(clearance);
    renderOffices(clearance.offices);
    return true;
}

function loadPage() {
    const period = loadSection(["period-context", "deadline-section"], loadDeadline,
        text => setText("deadlineStatus", text));
    return loadSection(["clearance-progress", "clearance"],
        () => loadOfficeClearance(period), showClearanceError);
}

initializePage(loadPage);

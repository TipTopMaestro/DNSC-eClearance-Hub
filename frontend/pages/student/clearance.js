import { initializePage, setText, setStatus, loadClearance, resetSummary, renderSummary } from "./student-page.js";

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
        row.className = "office-row";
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

async function loadPage() {
    resetSummary();
    for (const id of ["periodName", "deadline", "daysRemaining"]) setText(id, "—");
    setText("deadlineStatus", "");
    document.querySelector("#officeList").replaceChildren();

    const result = await loadClearance();
    if (!result) return false;

    const { period, clearance } = result;
    setText("periodName", period.name);
    setText("deadline", period.deadline);
    setText("daysRemaining", period.days_remaining + " calendar day(s) remaining");
    setText("deadlineStatus", period.is_open
        ? "Clearance period is open."
        : "Clearance deadline has passed.");
    renderSummary(clearance);
    renderOffices(clearance.offices);
    return true;
}

initializePage(loadPage);

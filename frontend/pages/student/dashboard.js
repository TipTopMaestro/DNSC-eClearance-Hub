import { dashboardReady } from "../../shared/dashboard.js";
import { redirectToLogin, redirectToForbidden } from "../../shared/navigation.js";
import {
    getStudentProfile,
    getMyClearance,
    generateClearanceSlip
} from "../../services/student.js";
import { getCurrentPeriod } from "../../services/common.js";

const OFFICE_NAMES = {
    REGISTRAR: "Registrar",
    LIBRARY: "Library",
    ACCOUNTING: "Accounting",
    STUDENT_AFFAIRS: "Student Affairs"
};

let currentPeriodId = null;
let eligibleForSlip = false;

const refreshBtn = document.querySelector("#refreshBtn");
const generateSlipBtn = document.querySelector("#generateSlipBtn");
const studentMessage = document.querySelector("#studentMessage");
const slipMessage = document.querySelector("#slipMessage");

function setText(id, value) {
    document.getElementById(id).textContent = value ?? "—";
}

function handleError(error, element) {
    if (error.status === 401 || error.status === 403) {
        document.querySelector("#dashboard").hidden = true;
        if (error.status === 401) {
            redirectToLogin();
        } else {
            redirectToForbidden();
        }
        return;
    }

    element.textContent = error.message || "Unable to complete the request.";
}

function setStatus(element, status) {
    element.className = "status " + (
        status === "CLEARED" ? "status-cleared" :
        status === "HOLD" ? "status-hold" : "status-neutral"
    );
    element.textContent = status;
}

function renderProfile(student) {
    setText("studentName", student.full_name);
    setText("studentId", student.student_id);
    setText("program", student.program);
    setText("yearLevel", student.year_level);
}

function renderPeriod(period) {
    setText("periodName", period.name);
    setText("deadline", period.deadline);
    setText("daysRemaining", period.days_remaining + " calendar day(s) remaining");
    setText(
        "deadlineStatus",
        period.is_open ? "Clearance period is open." : "Clearance deadline has passed."
    );
}

function renderClearance(clearance) {
    setStatus(document.querySelector("#overallStatus"), clearance.overall_status);

    const offices = clearance.offices;
    const clearedCount = offices.filter(office => office.status === "CLEARED").length;
    const percentage = offices.length ? Math.round(clearedCount / offices.length * 100) : 0;

    setText("progressText", clearedCount + " of " + offices.length + " offices cleared");
    document.querySelector("#progressFill").style.width = percentage + "%";
    document.querySelector("#progressBar").setAttribute("aria-valuenow", String(percentage));

    const officeList = document.querySelector("#officeList");
    officeList.replaceChildren();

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
        officeList.appendChild(row);
    }

    eligibleForSlip = clearance.overall_status === "CLEARED";
    setText("slipEligibility", eligibleForSlip
        ? "Your clearance is complete. You may generate a signed QR slip."
        : "Resolve all remaining holds before generating a slip.");
}

function clearSlip() {
    document.querySelector("#slipPreview").hidden = true;
    document.querySelector("#qrCode").removeAttribute("src");
    document.querySelector("#slipToken").value = "";

    for (const id of ["slipName", "slipStudentId", "slipPeriod", "slipExpires"]) {
        setText(id, "");
    }

    slipMessage.textContent = "";
}

function resetClearance() {
    currentPeriodId = null;
    eligibleForSlip = false;
    setStatus(document.querySelector("#overallStatus"), "Unavailable");

    for (const id of ["periodName", "deadline", "daysRemaining"]) {
        setText(id, "—");
    }
    setText("deadlineStatus", "");
    setText("progressText", "Awaiting clearance data");
    document.querySelector("#progressFill").style.width = "0%";
    document.querySelector("#progressBar").setAttribute("aria-valuenow", "0");
    document.querySelector("#officeList").replaceChildren();
    setText("slipEligibility", "Clearance must be verified before generating a slip.");
}

async function loadDashboard() {
    refreshBtn.disabled = true;
    generateSlipBtn.disabled = true;
    clearSlip();
    resetClearance();

    setText("studentName", "Student");
    for (const id of ["studentId", "program", "yearLevel"]) {
        setText(id, "—");
    }

    studentMessage.textContent = "Loading student data...";

    try {
        const student = await getStudentProfile();
        renderProfile(student);

        let period;
        try {
            period = await getCurrentPeriod();
        } catch (error) {
            if (error.status === 404) {
                studentMessage.textContent = "No clearance period has started.";
                return;
            }
            throw error;
        }

        renderPeriod(period);
        const clearance = await getMyClearance(period.period_id);
        renderClearance(clearance);
        currentPeriodId = period.period_id;
        studentMessage.textContent = "Clearance information is up to date.";
    } catch (error) {
        resetClearance();
        handleError(error, studentMessage);
    } finally {
        refreshBtn.disabled = false;
        generateSlipBtn.disabled = !eligibleForSlip || currentPeriodId === null;
    }
}

refreshBtn.addEventListener("click", loadDashboard);

generateSlipBtn.addEventListener("click", async () => {
    if (!eligibleForSlip || currentPeriodId === null) return;

    generateSlipBtn.disabled = true;
    refreshBtn.disabled = true;
    clearSlip();
    slipMessage.textContent = "Generating signed clearance slip...";

    try {
        const slip = await generateClearanceSlip(currentPeriodId);

        if (typeof slip.qr_code !== "string" ||
            !/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(slip.qr_code)) {
            throw new Error("Invalid QR image received.");
        }

        setText("slipName", slip.full_name);
        setText("slipStudentId", slip.student_id);
        setText("slipPeriod", slip.period_name);

        const expiration = new Date(slip.expires_at).toLocaleString("en-PH", {
            timeZone: "Asia/Manila"
        });
        setText("slipExpires", "Expires: " + expiration + " (Philippine time)");
        document.querySelector("#qrCode").src = slip.qr_code;
        document.querySelector("#slipToken").value = slip.token;
        document.querySelector("#slipPreview").hidden = false;
        slipMessage.textContent = "Clearance slip generated successfully.";
    } catch (error) {
        if (error.status === 409) {
            resetClearance();
            setText("slipEligibility", "Clearance may have changed. Refresh your status.");
        }
        handleError(error, slipMessage);
    } finally {
        refreshBtn.disabled = false;
        generateSlipBtn.disabled = !eligibleForSlip || currentPeriodId === null;
    }
});

async function initializeStudentDashboard() {
    const user = await dashboardReady;
    if (user) await loadDashboard();
}

initializeStudentDashboard();

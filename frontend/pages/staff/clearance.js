import { getStudents, getOfficeClearance, updateOfficeClearance } from "../../services/staff.js";
import { startPage, setText, message, currentPeriod, handleError, isPageVisible, formatDateTime } from "./staff-page.js";

const studentSelect = document.querySelector("#studentSelect");
const refresh = document.querySelector("#refreshBtn");
const recordCard = document.querySelector("#recordCard");
const form = document.querySelector("#clearanceForm");
const decision = document.querySelector("#decision");
const reason = document.querySelector("#reason");
const reasonGroup = document.querySelector("#reasonGroup");
const save = document.querySelector("#saveBtn");
let period = null;
let students = [];
let record = null;
let user = null;
let busy = false;

function toggleReason() {
    const hold = decision.value === "HOLD";
    reasonGroup.hidden = !hold;
    reason.required = hold;
    reason.disabled = busy || !record || !hold;
    if (!hold) reason.value = "";
}

function setBusy(value) {
    busy = value;
    const visible = isPageVisible();
    refresh.disabled = value || !visible;
    studentSelect.disabled = value || !visible || !period || !students.length;
    decision.disabled = value || !visible || !record;
    save.disabled = value || !visible || !record;
    toggleReason();
}

function clearRecord() {
    record = null;
    recordCard.hidden = true;
    reason.value = "";
}

function renderRecord(data) {
    if (data.office !== user.office || data.student_id !== studentSelect.value || data.period_id !== period.period_id) {
        throw new Error("Unexpected clearance record. Refresh before continuing.");
    }
    if (!["CLEARED", "HOLD"].includes(data.status)) throw new Error("Unexpected clearance status.");
    const student = students.find(item => item.student_id === data.student_id);
    setText("selectedStudent", (student?.full_name ?? data.student_id) + " (" + data.student_id + ")");
    setText("recordOffice", data.office);
    const status = document.querySelector("#recordStatus");
    status.className = "status " + (data.status === "CLEARED" ? "status-cleared" : "status-hold");
    status.textContent = data.status;
    setText("recordReason", data.reason);
    setText("recordUpdated", formatDateTime(data.updated_at));
    decision.value = data.status;
    reason.value = data.status === "HOLD" ? data.reason ?? "" : "";
    record = data;
    recordCard.hidden = false;
    toggleReason();
}

async function loadSelected() {
    clearRecord();
    if (!period || !studentSelect.value) {
        message(period ? "Select a student to view their clearance." : "No clearance period has started.");
        return;
    }
    setBusy(true);
    message("Loading office clearance...");
    try {
        const data = await getOfficeClearance(studentSelect.value, period.period_id);
        renderRecord(data);
        message("Office clearance loaded.");
    } catch (error) {
        clearRecord();
        handleError(error);
    } finally {
        setBusy(false);
    }
}

async function load() {
    const preferred = studentSelect.value || new URLSearchParams(window.location.search).get("student_id");
    clearRecord();
    period = null;
    students = [];
    studentSelect.replaceChildren(new Option("Select a student", ""));
    setText("periodName", "—");
    setText("periodStatus", "");
    setBusy(true);
    message("Loading period and students...");

    try {
        period = await currentPeriod();
        if (!period) {
            message("No clearance period has started.");
            return;
        }
        setText("periodName", period.name);
        setText("periodStatus", period.is_open ? "Deadline: " + period.deadline : "Deadline has passed: " + period.deadline);
        students = await getStudents();
        for (const student of students) {
            studentSelect.add(new Option(student.full_name + " (" + student.student_id + ")", student.student_id));
        }
        if (preferred && students.some(student => student.student_id === preferred)) {
            studentSelect.value = preferred;
            await loadSelected();
        } else {
            message(students.length ? "Select a student to view their clearance." : "No students found.");
        }
    } catch (error) {
        clearRecord();
        handleError(error);
    } finally {
        setBusy(false);
    }
}

form.addEventListener("submit", async event => {
    event.preventDefault();
    if (busy || !record || !period || !isPageVisible()) return;
    const status = decision.value;
    const holdReason = reason.value.trim();
    if (!["CLEARED", "HOLD"].includes(status)) return;
    if (status === "HOLD" && (!holdReason || holdReason.length > 500)) {
        message("A HOLD requires a reason of 1–500 characters.");
        reason.focus();
        return;
    }
    const body = { status, reason: status === "HOLD" ? holdReason : null };
    if (!window.confirm("Save " + status + " for " + record.student_id + " in " + user.office + "?")) return;

    setBusy(true);
    message("Saving clearance decision...");
    try {
        const data = await updateOfficeClearance(record.student_id, period.period_id, body);
        renderRecord(data);
        message("Clearance decision saved.");
    } catch (error) {
        // A connection failure could have occurred after the server saved the change.
        // Require a fresh read rather than displaying an uncertain previous decision.
        clearRecord();
        handleError(error);
        if (isPageVisible()) {
            document.querySelector("#staffMessage").textContent += " Refresh the record before retrying.";
        }
    } finally {
        setBusy(false);
    }
});

startPage(async account => {
    user = account;
    decision.addEventListener("change", toggleReason);
    studentSelect.addEventListener("change", loadSelected);
    refresh.addEventListener("click", load);
    await load();
});

import {
    getStudents,
    getOfficeClearance,
    updateOfficeClearance
} from "../../../services/staff.js";
import {
    startPage,
    setText,
    message,
    currentPeriod,
    handleError,
    isPageVisible,
    formatDateTime
} from "./staff-page.js";
import { renderTableState } from "../../../components/ui/table.js";
import { setStatus } from "../../../components/ui/status.js";
import { showNotification } from "../../../components/ui/notification.js";

const search = document.querySelector("#search");
const refresh = document.querySelector("#refreshBtn");
const rows = document.querySelector("#studentRows");
const dialog = document.querySelector("#clearanceDialog");
const recordCard = document.querySelector("#recordCard");
const form = document.querySelector("#clearanceForm");
const decision = document.querySelector("#decision");
const reason = document.querySelector("#reason");
const reasonGroup = document.querySelector("#reasonGroup");
const save = document.querySelector("#saveBtn");
const refreshRecord = document.querySelector("#refreshRecordBtn");
const closeDialog = document.querySelector("#closeClearanceDialogBtn");
const studentFields = ["student_id", "full_name", "program", "year_level", "action"];

let students = [];
let selectedStudent = null;
let period = null;
let record = null;
let user = null;
let busy = false;

function dialogMessage(text, error = false) {
    setText("clearanceMessage", text);
    document.querySelector("#clearanceMessage").toggleAttribute("data-error", error);
}

function toggleReason() {
    const hold = decision.value === "HOLD";
    reasonGroup.hidden = !hold;
    reason.required = hold;
    reason.disabled = busy || !record || !hold || !isPageVisible();
    if (!hold) reason.value = "";
}

function setBusy(value) {
    busy = value;
    const visible = isPageVisible();
    refreshRecord.disabled = value || !visible || !selectedStudent;
    decision.disabled = value || !visible || !record;
    save.disabled = value || !visible || !record;
    closeDialog.disabled = value;
    toggleReason();
}

function clearRecord() {
    record = null;
    recordCard.hidden = true;
    reason.value = "";
    setBusy(busy);
}

function renderRecord(data) {
    if (
        data.office !== user.office ||
        data.student_id !== selectedStudent.student_id ||
        data.period_id !== period.period_id
    ) {
        throw new Error("Unexpected clearance record. Refresh before continuing.");
    }
    if (!["CLEARED", "HOLD"].includes(data.status)) {
        throw new Error("Unexpected clearance status.");
    }

    setText(
        "selectedStudent",
        (selectedStudent.full_name ?? selectedStudent.student_id) +
            " (" + selectedStudent.student_id + ")"
    );
    setText("recordOffice", data.office);
    setStatus(document.querySelector("#recordStatus"), data.status);
    setText("recordReason", data.reason);
    setText("recordUpdated", formatDateTime(data.updated_at));
    decision.value = data.status;
    reason.value = data.status === "HOLD" ? data.reason ?? "" : "";
    record = data;
    recordCard.hidden = false;
    toggleReason();
}

async function loadManagedRecord() {
    if (busy || !selectedStudent) return;

    clearRecord();
    period = null;
    setText("periodName", "—");
    setText("periodStatus", "");
    setBusy(true);
    dialogMessage("Loading current period and office clearance...");

    try {
        period = await currentPeriod();
        if (!period) {
            dialogMessage("No clearance period has started.");
            return;
        }

        setText("periodName", period.name);
        setText(
            "periodStatus",
            period.is_open
                ? "Clearance period is open. Deadline: " + period.deadline
                : "Clearance deadline has passed: " + period.deadline
        );

        const data = await getOfficeClearance(
            selectedStudent.student_id,
            period.period_id
        );
        renderRecord(data);
        dialogMessage("Office clearance loaded.");
    } catch (error) {
        clearRecord();
        handleError(error, () => {
            dialogMessage("We could not load this student's clearance. Select Refresh record to try again.", true);
        });
    } finally {
        setBusy(false);
    }
}

function openManageDialog(student) {
    if (busy || !isPageVisible()) return;

    selectedStudent = student;
    setText(
        "selectedStudent",
        (student.full_name ?? student.student_id) + " (" + student.student_id + ")"
    );
    setText("recordOffice", user.office);
    setText("periodName", "—");
    setText("periodStatus", "");
    clearRecord();
    dialogMessage("");
    dialog.showModal();
    void loadManagedRecord();
}

function render() {
    const query = search.value.trim().toLowerCase();
    const matches = students.filter(student =>
        [student.student_id, student.full_name, student.program, student.year_level]
            .some(value => String(value ?? "").toLowerCase().includes(query))
    );

    rows.closest(".table-scroll").setAttribute("aria-busy", "false");
    rows.replaceChildren();

    if (!matches.length) {
        renderTableState(
            "studentRows",
            query ? "No students match your search." : "No student records are available.",
            studentFields
        );
    }

    for (const student of matches) {
        const row = document.createElement("tr");
        for (const value of [
            student.student_id,
            student.full_name,
            student.program,
            student.year_level
        ]) {
            const cell = document.createElement("td");
            cell.textContent = value ?? "—";
            row.append(cell);
        }

        const action = document.createElement("td");
        const button = document.createElement("button");
        action.className = "table-action-cell";
        button.className = "btn btn-outline table-action";
        button.type = "button";
        button.textContent = "Manage";
        button.setAttribute(
            "aria-label",
            "Manage clearance for " + (student.full_name ?? student.student_id)
        );
        button.setAttribute("aria-haspopup", "dialog");
        button.setAttribute("aria-controls", "clearanceDialog");
        button.addEventListener("click", () => openManageDialog(student));
        action.append(button);
        row.append(action);
        rows.append(row);
    }

    setText("resultCount", matches.length + " of " + students.length + " students");
}

async function load() {
    refresh.disabled = true;
    search.disabled = true;
    students = [];
    renderTableState("studentRows", "Loading student records…", studentFields, "loading");
    setText("resultCount", "");
    message("Loading students...");

    try {
        students = await getStudents();
        render();
        search.disabled = false;
        message(students.length ? "Student masterlist loaded." : "No students found.");
    } catch (error) {
        renderTableState(
            "studentRows",
            "Student records could not be loaded. Use Refresh to try again.",
            studentFields,
            "error"
        );
        handleError(error);
    } finally {
        if (isPageVisible()) refresh.disabled = false;
    }
}

form.addEventListener("submit", async event => {
    event.preventDefault();
    if (busy || !record || !period || !selectedStudent || !isPageVisible()) return;

    const status = decision.value;
    const holdReason = reason.value.trim();
    if (!["CLEARED", "HOLD"].includes(status)) return;
    if (status === "HOLD" && (!holdReason || holdReason.length > 500)) {
        dialogMessage("Enter a reason for putting this clearance on hold (1 to 500 characters).", true);
        reason.focus();
        return;
    }

    const body = { status, reason: status === "HOLD" ? holdReason : null };
    setBusy(true);
    dialogMessage("Saving clearance decision...");
    try {
        const data = await updateOfficeClearance(
            selectedStudent.student_id,
            period.period_id,
            body
        );
        renderRecord(data);
        dialog.close();
        showNotification(
            "Clearance decision saved for " + selectedStudent.student_id + "."
        );
    } catch (error) {
        clearRecord();
        handleError(error, text => {
            const detail = error.status === 0 || error.status >= 500
                ? "We could not confirm whether your decision was saved."
                : text;
            dialogMessage(detail + " Select Refresh record before trying again.", true);
        });
    } finally {
        setBusy(false);
    }
});

startPage(async account => {
    user = account;
    decision.addEventListener("change", toggleReason);
    refresh.addEventListener("click", load);
    refreshRecord.addEventListener("click", loadManagedRecord);
    closeDialog.addEventListener("click", () => {
        if (!busy) dialog.close();
    });
    dialog.addEventListener("cancel", event => {
        if (busy) event.preventDefault();
    });
    search.addEventListener("input", render);
    await load();
});

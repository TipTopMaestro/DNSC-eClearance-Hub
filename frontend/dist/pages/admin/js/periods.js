import {
    createClearancePeriod,
    getClearancePeriods,
    updateClearancePeriod
} from "../../../services/admin.js";

import {
    startPage,
    currentPeriod,
    setText,
    message,
    handleError,
    isPageVisible
} from "./admin-page.js";

const refresh = document.querySelector("#refreshBtn");
const openCreateDialog = document.querySelector("#openCreateDialog");
const createDialog = document.querySelector("#createPeriodDialog");
const periodCreatedDialog = document.querySelector("#periodCreatedDialog");
const cancelCreate = document.querySelector("#cancelCreateBtn");
const createForm = document.querySelector("#createPeriodForm");
const createName = document.querySelector("#createName");
const createStartDate = document.querySelector("#createStartDate");
const createDays = document.querySelector("#createWorkingDays");
const saveCreate = document.querySelector("#saveCreateBtn");
const createDialogMessage = document.querySelector("#createDialogMessage");

const editCurrent = document.querySelector("#editCurrentBtn");
const updateForm = document.querySelector("#updatePeriodForm");
const updateName = document.querySelector("#updateName");
const updateStartDate = document.querySelector("#updateStartDate");
const updateDays = document.querySelector("#updateWorkingDays");
const saveUpdate = document.querySelector("#saveUpdateBtn");
const cancelUpdate = document.querySelector("#cancelUpdateBtn");

let periods = [];
let currentRecord = null;
let busy = false;
let loadingPeriods = false;
let loadSequence = 0;
let periodsReady = false;

function showCreateMessage(text, error = false) {
    createDialogMessage.textContent = text;
    createDialogMessage.toggleAttribute("data-error", error);
}

function controls() {
    const unavailable = busy || !isPageVisible();
    const periodUnavailable = unavailable || loadingPeriods || !periodsReady || !currentRecord;

    refresh.disabled = unavailable || loadingPeriods;
    openCreateDialog.disabled = unavailable;
    cancelCreate.disabled = unavailable;
    editCurrent.disabled = periodUnavailable;

    for (const element of [
        updateName,
        updateDays,
        saveUpdate,
        cancelUpdate
    ]) {
        element.disabled = periodUnavailable;
    }

    updateStartDate.disabled =
        periodUnavailable || currentRecord?.start_date_locked === true;

    for (const element of [
        createName,
        createStartDate,
        createDays
    ]) {
        element.disabled = unavailable;
    }
    saveCreate.disabled = unavailable;
}

function setBusy(value) {
    busy = value;
    controls();
}

function renderCurrent(period) {
    for (const id of [
        "periodName",
        "currentId",
        "currentStart",
        "currentDeadline"
    ]) {
        setText(id, "—");
    }

    setText("periodStatus", "");
    currentRecord = null;

    if (!period) {
        setText("periodStatus", "No clearance period has started.");
        editCurrent.disabled = true;
        updateForm.hidden = true;
        return;
    }

    currentRecord = periods.find(record =>
        String(record.period_id) === String(period.period_id)
    ) ?? null;

    setText("periodName", period.name);
    setText("currentId", period.period_id);
    setText("currentStart", period.start_date);
    setText("currentDeadline", period.deadline);
    setText(
        "periodStatus",
        period.is_open
            ? "Clearance period is open."
            : "Clearance deadline has passed."
    );

    if (currentRecord) {
        updateName.value = currentRecord.name;
        updateStartDate.value = currentRecord.start_date;
        updateDays.value = "";
        setText(
            "updateStartDateHelp",
            currentRecord.start_date_locked
                ? "This period has already started."
                : "The start date may be updated."
        );
        setText(
            "existingDeadline",
            "Existing deadline: " + currentRecord.deadline
        );
    }

    editCurrent.disabled =
        !periodsReady ||
        !currentRecord ||
        !Number.isSafeInteger(currentRecord.version) ||
        currentRecord.version < 1;
}

async function loadData(sequence = ++loadSequence) {
    periodsReady = false;
    controls();

    const [records, current] = await Promise.all([
        getClearancePeriods(),
        currentPeriod()
    ]);

    if (sequence !== loadSequence) return;

    if (
        !Array.isArray(records) ||
        records.some(period =>
            !Number.isSafeInteger(period.version) || period.version < 1
        )
    ) {
        throw new Error("Unexpected clearance period response.");
    }

    periods = records;
    periodsReady = true;
    renderCurrent(current);
    controls();
}

async function load() {
    if (busy || loadingPeriods) return;

    const sequence = ++loadSequence;
    loadingPeriods = true;
    controls();
    message("Loading clearance periods...");

    try {
        await loadData(sequence);
        if (sequence === loadSequence && !busy) message("");
    } catch (error) {
        if (sequence !== loadSequence) return;
        periods = [];
        periodsReady = false;
        renderCurrent(null);
        controls();
        handleError(error);
    } finally {
        if (sequence === loadSequence) {
            loadingPeriods = false;
            controls();
        }
    }
}

function validatePeriod(nameValue, dateValue, daysValue, requireDays, notify = message) {
    const workingDays = daysValue.trim() === "" ? null : Number(daysValue);

    if (
        !nameValue ||
        nameValue.length > 100 ||
        !dateValue ||
        dateValue < "2000-01-01" ||
        dateValue > "2098-12-31"
    ) {
        notify("Enter a valid name and start date.");
        return null;
    }

    if (
        workingDays !== null &&
        (!Number.isInteger(workingDays) || workingDays < 1 || workingDays > 365)
    ) {
        notify("Enter 1–365 working days.");
        return null;
    }

    if (requireDays && workingDays === null) {
        notify("Working days are required for a new period.");
        return null;
    }

    return {
        name: nameValue,
        start_date: dateValue,
        working_days: workingDays
    };
}

function showSavedPeriod(saved, title, daysText) {
    setText("resultTitle", title);
    setText("createdId", saved.period_id);
    setText("createdName", saved.name);
    setText("createdStart", saved.start_date);
    setText("createdDays", daysText);
    setText("createdDeadline", saved.deadline);
    periodCreatedDialog.showModal();
}

async function refreshAfterSave() {
    try {
        await loadData();
    } catch (error) {
        periods = [];
        periodsReady = false;
        renderCurrent(null);
        controls();
        handleError(error);

        if (isPageVisible()) {
            message(
                "Period saved successfully, but the current period could not be refreshed."
            );
        }
    }
}

async function saveCurrentPeriod(event) {
    event.preventDefault();
    if (busy || saveUpdate.disabled || !currentRecord) return;

    const body = validatePeriod(
        updateName.value.trim(),
        updateStartDate.value,
        updateDays.value,
        false
    );
    if (!body) return;

    if (
        body.start_date !== currentRecord.start_date &&
        body.working_days === null
    ) {
        message("Enter working days when changing the start date.");
        return;
    }

    if (
        !Number.isSafeInteger(currentRecord.version) ||
        currentRecord.version < 1
    ) {
        message("Invalid period version. Refresh the current period.");
        return;
    }
    body.version = currentRecord.version;

    setBusy(true);
    message("Updating current clearance period...");

    try {
        const saved = await updateClearancePeriod(
            currentRecord.period_id,
            body
        );
        showSavedPeriod(
            saved,
            "Updated Clearance Period",
            saved.working_days ?? "Existing deadline retained"
        );
        updateForm.hidden = true;
        message("Clearance period updated.");
        await refreshAfterSave();
    } catch (error) {
        const staleVersion =
            error.status === 409 &&
            error.data?.detail?.code === "STALE_PERIOD_VERSION";

        if (staleVersion) {
            periodsReady = false;
            message(
                "Another administrator updated this clearance period. Your changes were not saved. Review your draft, then refresh before editing again."
            );
        } else {
            handleError(error);
            if (
                (error.status === 0 || error.status >= 500) &&
                isPageVisible()
            ) {
                periodsReady = false;
                message(
                    "The save outcome could not be confirmed. Refresh the current period before retrying."
                );
            }
        }
    } finally {
        setBusy(false);
    }
}

async function createPeriod(event) {
    event.preventDefault();
    if (busy || saveCreate.disabled) return;

    const body = validatePeriod(
        createName.value.trim(),
        createStartDate.value,
        createDays.value,
        true,
        text => {
            showCreateMessage(text, true);
        }
    );
    if (!body) {
        createForm.querySelector(":invalid")?.focus();
        return;
    }

    setBusy(true);
    showCreateMessage("Creating clearance period...");
    message("Creating clearance period...");

    try {
        const saved = await createClearancePeriod(body);
        createDialog.close();
        showSavedPeriod(saved, "Created Clearance Period", saved.working_days);
        createForm.reset();
        createDays.value = "10";
        message("Clearance period created.");
        ++loadSequence;
        loadingPeriods = false;
        setBusy(false);
        void load();
    } catch (error) {
        handleError(error, text => {
            const detail = error.status === 0 || error.status >= 500
                ? "We couldn?t confirm whether the period was saved. Close this dialog and refresh before trying again."
                : error.status === 422
                    ? "Check the period name, start date, and working days, then try again."
                    : text;
            showCreateMessage(detail, true);
            message("");
        });
    } finally {
        setBusy(false);
    }
}

startPage(async () => {
    refresh.addEventListener("click", load);
    openCreateDialog.addEventListener("click", () => {
        if (!openCreateDialog.disabled) {
            showCreateMessage("");
            createDialog.showModal();
        }
    });
    cancelCreate.addEventListener("click", () => createDialog.close());
    createDialog.addEventListener("cancel", event => {
        if (cancelCreate.disabled) event.preventDefault();
    });
    editCurrent.addEventListener("click", () => {
        if (!busy && currentRecord) {
            updateForm.hidden = false;
            updateName.focus();
        }
    });
    cancelUpdate.addEventListener("click", () => {
        updateForm.hidden = true;
        renderCurrent(currentRecord);
        message("Editing cancelled.");
    });
    updateForm.addEventListener("submit", saveCurrentPeriod);
    createForm.addEventListener("submit", createPeriod);

    await load();
});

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
import { showNotification } from "../../../components/ui/notification.js";

const refresh = document.querySelector("#refreshBtn");
const openCreateDialog = document.querySelector("#openCreateDialog");
const createDialog = document.querySelector("#createPeriodDialog");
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
const result = document.querySelector("#createdResult");

let periods = [];
let currentRecord = null;
let busy = false;
let periodsReady = false;

function controls() {
    const unavailable = busy || !isPageVisible();
    const periodUnavailable = unavailable || !periodsReady || !currentRecord;

    refresh.disabled = unavailable;
    openCreateDialog.disabled = unavailable;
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
        createDays,
        saveCreate
    ]) {
        element.disabled = unavailable;
    }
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

async function loadData() {
    periodsReady = false;
    controls();

    const [records, current] = await Promise.all([
        getClearancePeriods(),
        currentPeriod()
    ]);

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
    if (busy) return;

    setBusy(true);
    message("Loading clearance periods...");

    try {
        await loadData();
        message("Clearance periods loaded.");
    } catch (error) {
        periods = [];
        periodsReady = false;
        renderCurrent(null);
        controls();
        handleError(error);
    } finally {
        setBusy(false);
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
    result.hidden = false;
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

    result.hidden = true;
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
        showNotification("Clearance period updated.");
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
            createDialogMessage.textContent = text;
        }
    );
    if (!body) return;

    createDialogMessage.textContent = "";
    result.hidden = true;
    setBusy(true);
    createDialogMessage.textContent = "Creating clearance period...";
    message("Creating clearance period...");

    try {
        const saved = await createClearancePeriod(body);
        showSavedPeriod(saved, "Created Clearance Period", saved.working_days);
        createDialog.close();
        createForm.reset();
        createDays.value = "10";
        message("Clearance period created.");
        showNotification("Clearance period created.");
        await refreshAfterSave();
    } catch (error) {
        handleError(error, text => {
            createDialogMessage.textContent = text;
        });
    } finally {
        setBusy(false);
    }
}

startPage(async () => {
    refresh.addEventListener("click", load);
    openCreateDialog.addEventListener("click", () => {
        if (!busy) {
            createDialogMessage.textContent = "";
            createDialog.showModal();
        }
    });
    document.querySelector("#cancelCreateBtn").addEventListener("click", () => {
        createDialog.close();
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

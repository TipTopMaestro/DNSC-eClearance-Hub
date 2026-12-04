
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


const refresh =
    document.querySelector("#refreshBtn");

const selector =
    document.querySelector("#periodSelector");

const form =
    document.querySelector("#periodForm");

const name =
    document.querySelector("#name");

const startDate =
    document.querySelector("#startDate");

const days =
    document.querySelector("#workingDays");

const save =
    document.querySelector("#createBtn");

const cancel =
    document.querySelector("#cancelEditBtn");

const result =
    document.querySelector("#createdResult");

const existingDeadline =
    document.querySelector("#existingDeadline");


let periods = [];
let busy = false;
let periodsReady = false;


// Return the selected existing period,
// or null when creating a new period.
function selectedPeriod() {
    return periods.find(period =>
        String(period.period_id) === selector.value
    ) ?? null;
}


// Enable and disable controls consistently.

function controls() {
    const unavailable =
        busy || !isPageVisible();

    const disabled =
        unavailable || !periodsReady;

    const selected = selectedPeriod();

    // Refresh remains available after a conflict.
    refresh.disabled = unavailable;

    for (const element of [
        selector,
        name,
        days,
        save,
        cancel
    ]) {
        element.disabled = disabled;
    }

    startDate.disabled =
        disabled ||
        selected?.start_date_locked === true;
}



function setBusy(value) {
    busy = value;
    controls();
}


// Populate the form using the selected period.
function renderForm() {
    const selected = selectedPeriod();

    if (!selected) {
        setText(
            "formTitle",
            "Create Clearance Period"
        );

        name.value = "";
        startDate.value = "";
        days.value = "10";
        days.required = true;

        existingDeadline.hidden = true;
        cancel.hidden = true;

        setText("startDateHelp", "");

        setText(
            "workingDaysHelp",
            "Enter 1–365 working days."
        );

        save.textContent = "Create period";

    } else {
        setText(
            "formTitle",
            "Update Clearance Period"
        );

        name.value = selected.name;
        startDate.value = selected.start_date;

        // Do not guess the original working-day count.
        days.value = "";
        days.required = false;

        setText(
            "existingDeadline",
            "Existing deadline: " +
            selected.deadline
        );

        existingDeadline.hidden = false;
        cancel.hidden = false;

        setText(
            "startDateHelp",

            selected.start_date_locked
                ? "This period has already started."
                : "The start date may be updated."
        );

        setText(
            "workingDaysHelp",
            "Leave blank to retain the deadline. " +
            "Enter a new total to recalculate it."
        );

        save.textContent = "Save changes";
    }

    controls();
}


// Render current clearance period information.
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

    if (!period) {
        setText(
            "periodStatus",
            "No clearance period has started."
        );

        return;
    }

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
}


// Populate the period selector safely.
function renderOptions(preferredId = "") {
    const defaultOption =
        document.createElement("option");

    defaultOption.value = "";
    defaultOption.textContent =
        "Create a new period";

    selector.replaceChildren(defaultOption);

    for (const period of periods) {
        const option =
            document.createElement("option");

        option.value =
            String(period.period_id);

        option.textContent =
            period.name +
            " — ID " +
            period.period_id;

        selector.append(option);
    }

    selector.value = periods.some(period =>
        String(period.period_id) ===
        String(preferredId)
    )
        ? String(preferredId)
        : "";

    renderForm();
}


// Retrieve the complete period list and
// current period through the existing APIs.

async function loadData(preferredId = "") {
    periodsReady = false;

    const [records, current] =
        await Promise.all([
            getClearancePeriods(),
            currentPeriod()
        ]);

    if (
        !Array.isArray(records) ||
        records.some(period =>
            !Number.isSafeInteger(period.version) ||
            period.version < 1
        )
    ) {
        throw new Error(
            "Unexpected clearance period response."
        );
    }

    periods = records;
    periodsReady = true;

    renderCurrent(current);
    renderOptions(preferredId);
}



// Refresh all period information.
async function load() {
    if (busy) return;

    const preferredId = selector.value;

    setBusy(true);
    message("Loading clearance periods...");

    try {
        await loadData(preferredId);

        message("Clearance periods loaded.");

    } catch (error) {
        periods = [];
        renderOptions();
        renderCurrent(null);

        handleError(error);

    } finally {
        setBusy(false);
    }
}


// Handle both creation and updating.
async function savePeriod(event) {
    event.preventDefault();

    if (busy || save.disabled) return;

    const selected = selectedPeriod();

    const workingDays =
        days.value.trim() === ""
            ? null
            : Number(days.value);

    const body = {
        name: name.value.trim(),
        start_date: startDate.value,
        working_days: workingDays
    };
    // Only existing periods require a version.
    if (selected) {
        if (
            !Number.isSafeInteger(selected.version) ||
            selected.version < 1
        ) {
            message(
                "Invalid period version. Refresh the period list."
            );

            return;
        }

        body.version = selected.version;
    }

    if (
        !body.name ||
        body.name.length > 100 ||
        !body.start_date ||
        body.start_date < "2000-01-01" ||
        body.start_date > "2098-12-31"
    ) {
        message("Enter a valid name and start date.");
        return;
    }

    if (
        workingDays !== null &&
        (
            !Number.isInteger(workingDays) ||
            workingDays < 1 ||
            workingDays > 365
        )
    ) {
        message("Enter 1–365 working days.");
        return;
    }

    if (!selected && workingDays === null) {
        message(
            "Working days are required for a new period."
        );

        return;
    }

    if (
        selected &&
        body.start_date !== selected.start_date &&
        workingDays === null
    ) {
        message(
            "Enter working days when changing " +
            "the start date."
        );

        return;
    }

    const confirmed = window.confirm(
        selected
            ? "Update this clearance period?\n\n" +
              "Existing clearance records will be preserved."
            : "Create this clearance period?"
    );

    if (!confirmed) return;

    result.hidden = true;
    setBusy(true);

    message(
        selected
            ? "Updating clearance period..."
            : "Creating clearance period..."
    );

    try {
        const saved = selected

            ? await updateClearancePeriod(
                selected.period_id,
                body
            )

            : await createClearancePeriod(body);

        setText(
            "resultTitle",

            selected
                ? "Updated Clearance Period"
                : "Created Clearance Period"
        );

        setText("createdId", saved.period_id);
        setText("createdName", saved.name);
        setText("createdStart", saved.start_date);

        setText(
            "createdDays",
            saved.working_days ??
            "Existing deadline retained"
        );

        setText(
            "createdDeadline",
            saved.deadline
        );

        result.hidden = false;

        message(
            selected
                ? "Clearance period updated."
                : "Clearance period created."
        );

        try {
            await loadData(saved.period_id);

        } catch (error) {
            periods = [];
            renderOptions();
            renderCurrent(null);

            handleError(error);

            if (isPageVisible()) {
                message(
                    "Period saved successfully, " +
                    "but the period list could not be refreshed."
                );
            }
        }

    } catch (error) {

        const staleVersion =
            error.status === 409 &&
            error.data?.detail?.code ===
                "STALE_PERIOD_VERSION";

        if (staleVersion) {

            // Preserve the administrator's draft.
            // Block further updates until refreshed.
            periodsReady = false;

            message(
                "Another administrator updated this " +
                "clearance period. Your changes were " +
                "not saved. Review your draft, then " +
                "refresh the period before editing again."
            );

        } else {

            handleError(error);

            if (
                (
                    error.status === 0 ||
                    error.status >= 500
                ) &&
                isPageVisible()
            ) {
                periodsReady = false;

                message(
                    "The save outcome could not be " +
                    "confirmed. Refresh the period " +
                    "list before retrying."
                );
            }
        }

    } finally {
        setBusy(false);
    }

}


// Initialize only after Admin authorization.
startPage(async () => {

    refresh.addEventListener("click", load);

    selector.addEventListener("change", () => {
        result.hidden = true;
        message("");
        renderForm();
    });

    cancel.addEventListener("click", () => {
        selector.value = "";
        result.hidden = true;

        message("Editing cancelled.");

        renderForm();
    });

    form.addEventListener(
        "submit",
        savePeriod
    );

    await load();
});

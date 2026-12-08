import {
    uploadOfficeImport
} from "../../../services/staff.js";

import {
    startPage,
    currentPeriod,
    setText,
    message,
    handleError,
    isPageVisible
} from "./staff-page.js";

import {
    showNotification
} from "../../../components/ui/notification.js";


const MAX_FILE_BYTES = 1_000_000;
const MAX_MANIFEST_BYTES = 16_384;

const FILENAME_PATTERN =
    /^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$/;


const form =
    document.querySelector("#importForm");

const fileInput =
    document.querySelector("#importFile");

const manifestInput =
    document.querySelector("#manifestFile");

const importBtn =
    document.querySelector("#importBtn");

const refreshBtn =
    document.querySelector("#refreshBtn");

const resultCard =
    document.querySelector("#importResult");


let period = null;
let extension = null;
let busy = false;


// Clear both file inputs together.
function clearFiles() {
    fileInput.value = "";
    manifestInput.value = "";
}



function updateControls() {

    const unavailable =
        busy || !isPageVisible();

    const canSelectFiles =
        !unavailable && period !== null;

    refreshBtn.disabled = unavailable;

    fileInput.disabled = !canSelectFiles;

    manifestInput.disabled = !canSelectFiles;

    importBtn.disabled =
        !canSelectFiles ||
        !fileInput.files.length ||
        !manifestInput.files.length;
}



function setBusy(value) {

    busy = value;

    updateControls();
}


async function loadPeriod() {

    setBusy(true);

    period = null;

    clearFiles();

    resultCard.hidden = true;

    setText("periodName", "—");
    setText("periodId", "—");
    setText("deadline", "—");

    message("Loading clearance period...");

    try {

        period = await currentPeriod();

        if (!period) {

            message(
                "No clearance period has started."
            );

            return;
        }

        setText(
            "periodName",
            period.name
        );

        setText(
            "periodId",
            period.period_id
        );

        setText(
            "deadline",
            period.deadline
        );

        message(
            "Select the original source file " +
            "and its signed manifest."
        );

    } catch (error) {

        handleError(error);

    } finally {

        setBusy(false);
    }
}


// Frontend validation provides immediate feedback.
// The backend remains authoritative.
function validateFiles(file, manifest) {

    if (!file || !manifest) {
        return (
            "Select both the source file " +
            "and signed manifest."
        );
    }

    if (
        !FILENAME_PATTERN.test(file.name) ||
        !file.name.endsWith(extension)
    ) {
        return (
            "Select a valid " +
            extension +
            " source file."
        );
    }

    if (
        manifest.name !==
        file.name + ".manifest.json"
    ) {
        return (
            "The manifest must match " +
            "the selected source filename."
        );
    }

    if (
        file.size === 0 ||
        manifest.size === 0
    ) {
        return "Both files must not be empty.";
    }

    if (file.size > MAX_FILE_BYTES) {
        return "The source file exceeds 1 MB.";
    }

    if (manifest.size > MAX_MANIFEST_BYTES) {
        return "The manifest exceeds 16 KB.";
    }

    return null;
}


form.addEventListener(
    "submit",
    async event => {

        event.preventDefault();

        if (
            busy ||
            !period ||
            !isPageVisible()
        ) {
            return;
        }

        const file = fileInput.files[0];

        const manifest = manifestInput.files[0];

        const validationError = validateFiles(
            file,
            manifest
        );

        if (validationError) {

            message(validationError);

            return;
        }

        resultCard.hidden = true;

        setBusy(true);

        message(
            "Verifying signature and " +
            "processing records..."
        );

        try {

            const result = await uploadOfficeImport(
                file,
                manifest,
                period.period_id
            );

            setText(
                "batchId",
                result.batch_id
            );

            setText(
                "importedFilename",
                file.name
            );

            setText(
                "importedOffice",
                result.office
            );

            setText(
                "acceptedCount",
                result.accepted
            );

            setText(
                "rejectedCount",
                result.rejected
            );

            setText(
                "resultMessage",

                result.accepted === 0
                    ? "No clearance records were accepted."

                    : result.rejected > 0
                        ? "Verified import completed with some rejected records."

                        : "All records were verified and imported successfully."
            );

            resultCard.hidden = false;

            clearFiles();

            message(
                "Signed import completed."
            );

            showNotification(
                "Import completed: " +
                result.accepted +
                " accepted, " +
                result.rejected +
                " rejected."
            );

        } catch (error) {

            handleError(error);

            if (
                error.status === 0 ||
                error.status >= 500
            ) {

                if (isPageVisible()) {

                    message(
                        "Import outcome could not be " +
                        "confirmed. Check Admin Import " +
                        "History before retrying."
                    );
                }
            }

        } finally {

            setBusy(false);
        }
    }
);


startPage(async user => {

    extension =
        user.office === "LIBRARY"
            ? ".xml"
            : ".csv";

    fileInput.accept = extension;

    setText(
        "formatInfo",

        user.office === "LIBRARY"

            ? "Upload an original Library XML export and its signed manifest."

            : "Upload an original Accounting CSV export and its signed manifest."
    );

    refreshBtn.addEventListener(
        "click",
        loadPeriod
    );

    fileInput.addEventListener(
        "change",
        updateControls
    );

    manifestInput.addEventListener(
        "change",
        updateControls
    );

    await loadPeriod();

}, {
    importOnly: true
});

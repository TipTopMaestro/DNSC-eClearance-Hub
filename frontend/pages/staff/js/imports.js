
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


const MAX_FILE_BYTES = 1_000_000;

const FILENAME_PATTERN =
    /^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$/;


const form =
    document.querySelector("#importForm");

const fileInput =
    document.querySelector("#importFile");

const importBtn =
    document.querySelector("#importBtn");

const refreshBtn =
    document.querySelector("#refreshBtn");

const resultCard =
    document.querySelector("#importResult");


let period = null;
let extension = null;
let busy = false;


function updateControls() {
    const unavailable =
        busy || !isPageVisible();

    refreshBtn.disabled = unavailable;

    fileInput.disabled =
        unavailable || period === null;

    importBtn.disabled =
        unavailable ||
        period === null ||
        !fileInput.files.length;
}


function setBusy(value) {
    busy = value;
    updateControls();
}


async function loadPeriod() {
    setBusy(true);

    period = null;
    fileInput.value = "";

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

        setText("periodName", period.name);
        setText("periodId", period.period_id);
        setText("deadline", period.deadline);

        message(
            "Select a file to import."
        );

    } catch (error) {
        handleError(error);

    } finally {
        setBusy(false);
    }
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

        if (!file) {
            message("Select a source file.");
            return;
        }

        if (
            !FILENAME_PATTERN.test(file.name) ||
            !file.name.endsWith(extension)
        ) {
            message(
                "Select a valid " +
                extension +
                " file with a supported filename."
            );

            return;
        }

        if (file.size === 0) {
            message("The selected file is empty.");
            return;
        }

        if (file.size > MAX_FILE_BYTES) {
            message(
                "The file exceeds the 1 MB limit."
            );

            return;
        }

        const confirmed = window.confirm(
            "Import " + file.name +
            " into " + period.name +
            " (period ID: " +
            period.period_id + ")?\n\n" +
            "Accepted records will update existing " +
            "clearance decisions for your office."
        );

        if (!confirmed) {
            return;
        }

        resultCard.hidden = true;

        setBusy(true);

        message("Processing imported records...");

        try {
            const result = await uploadOfficeImport(
                file,
                period.period_id
            );

            setText("batchId", result.batch_id);
            setText("importedFilename", file.name);
            setText("importedOffice", result.office);

            setText("acceptedCount", result.accepted);
            setText("rejectedCount", result.rejected);

            setText(
                "resultMessage",

                result.accepted === 0
                    ? "No clearance records were accepted."
                    : result.rejected > 0
                        ? "Import processed with some rejected records."
                        : "All records were accepted successfully."
            );

            resultCard.hidden = false;

            fileInput.value = "";

            message("Import processing completed.");

        } catch (error) {
            handleError(error);

            if (
                error.status === 0 ||
                error.status >= 500
            ) {
                if (isPageVisible()) {
                    message(
                        "Import outcome could not be confirmed. " +
                        "Check Admin Import History before retrying."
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
            ? "Upload a Library XML export."
            : "Upload an Accounting CSV export."
    );

    refreshBtn.addEventListener(
        "click",
        loadPeriod
    );

    fileInput.addEventListener(
        "change",
        updateControls
    );

    await loadPeriod();

}, {
    importOnly: true
});

import { downloadClearanceReport } from "../../services/report.js";
import { setText } from "../../utils/dom.js";
import { currentPeriod } from "../../services/common.js";

export function initializeReportDownload({ startPage, message, handleError, isPageVisible, access }) {
    const form = document.querySelector("#reportForm");
    const periodId = document.querySelector("#periodId");
    const format = document.querySelector("#format");
    const download = document.querySelector("#downloadBtn");

    function setBusy(value) {
        const disabled = value || !isPageVisible();
        periodId.disabled = disabled;
        format.disabled = disabled;
        download.disabled = disabled;
    }

    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (download.disabled) return;
        const id = Number(periodId.value);
        if (!Number.isSafeInteger(id) || id <= 0) {
            message("Enter a positive clearance period ID.");
            return;
        }
        setBusy(true);
        message("Preparing report...");
        try {
            await downloadClearanceReport(id, format.value);
            message("Report sent to the browser for download.");
        } catch (error) {
            handleError(error);
        } finally {
            setBusy(false);
        }
    });

    startPage(async () => {
        const period = await currentPeriod();
        if (period) {
            setText("periodName", period.name);
            periodId.value = String(period.period_id);
        } else {
            setText("periodName", "No clearance period has started.");
        }
        setBusy(false);
    }, access);
}

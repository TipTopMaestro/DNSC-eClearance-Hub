import { downloadClearanceReport, getReportPeriods } from "../../services/report.js";
import { setText } from "../../utils/dom.js";
import { currentPeriod } from "../../services/common.js";

export function initializeReportDownload({ startPage, message, handleError, isPageVisible, access }) {
    const form = document.querySelector("#reportForm");
    const periodSelect = document.querySelector("#periodId");
    const placeholder = periodSelect.options[0];
    const format = document.querySelector("#format");
    const download = document.querySelector("#downloadBtn");

    function setBusy(value) {
        periodSelect.disabled = value || !isPageVisible() || periodSelect.options.length === 1;
        format.disabled = periodSelect.disabled || !periodSelect.value;
        download.disabled = format.disabled;
    }

    periodSelect.addEventListener("change", () => setBusy(false));

    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (download.disabled) return;
        const id = Number(periodSelect.value);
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
        try {
            const [periods, current] = await Promise.all([getReportPeriods(), currentPeriod()]);
            placeholder.textContent = periods.length
                ? "Choose a clearance period"
                : "No clearance periods available";
            for (const { period_id, name } of periods) {
                periodSelect.add(new Option(`${name} (ID ${period_id})`, String(period_id)));
            }
            setText("periodName", current?.name ?? "No clearance period has started.");
            if (current) periodSelect.value = String(current.period_id);
            setBusy(false);
        } catch (error) {
            placeholder.textContent = "Clearance periods unavailable";
            throw error;
        }
    }, access);
}

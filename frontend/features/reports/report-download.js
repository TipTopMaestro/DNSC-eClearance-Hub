import { downloadClearanceReport, getReportPeriods } from "../../services/report.js";
import { setText } from "../../utils/dom.js";
import { currentPeriod } from "../../services/common.js";
import { loadSection } from "../../core/page-state.js";

export function initializeReportDownload({ startPage, message, handleError, isPageVisible, access }) {
    const form = document.querySelector("#reportForm");
    const periodSelect = document.querySelector("#periodId");
    const placeholder = periodSelect.options[0];
    const format = document.querySelector("#format");
    const download = document.querySelector("#downloadBtn");
    let currentPeriodId = null;

    function setBusy(value) {
        periodSelect.disabled = value || !isPageVisible() || periodSelect.options.length === 1;
        format.disabled = periodSelect.disabled || !periodSelect.value;
        download.disabled = format.disabled;
    }

    function selectCurrentPeriod() {
        if (periodSelect.value || currentPeriodId === null) return;
        if (![...periodSelect.options].some(option => option.value === currentPeriodId)) return;
        periodSelect.value = currentPeriodId;
        setBusy(false);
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
        const options = loadSection(["reportForm"], async () => {
            const periods = await getReportPeriods();
            placeholder.textContent = periods.length
                ? "Choose a clearance period"
                : "No clearance periods available";
            for (const { period_id, name } of periods) {
                periodSelect.add(new Option(`${name} (ID ${period_id})`, String(period_id)));
            }
            selectCurrentPeriod();
            setBusy(false);
        }, text => {
            placeholder.textContent = "Clearance periods unavailable";
            message(text);
        });
        const context = loadSection(["report-current-period"], async () => {
            const current = await currentPeriod();
            setText("periodName", current?.name ?? "No clearance period has started.");
            if (current) currentPeriodId = String(current.period_id);
            selectCurrentPeriod();
        }, () => setText("periodName", "Unavailable"));
        await Promise.all([options, context]);
    }, access);
}

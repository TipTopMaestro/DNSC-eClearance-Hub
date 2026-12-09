import { getMyClearance } from "../../services/student.js";
import { currentPeriod } from "../../services/common.js";
import { setStatus } from "../../components/ui/status.js";
import { setProgress } from "../../components/ui/progress.js";
import { setText } from "../../utils/dom.js";

// Only a missing current period is an empty state. Other failures propagate.
export async function loadClearance(periodRequest = currentPeriod()) {
    const period = await periodRequest;
    if (!period) return period;

    const clearance = await getMyClearance(period.period_id);
    return { period, clearance };
}

export function renderSummary(clearance) {
    setStatus(document.querySelector("#overallStatus"), clearance.overall_status);
    const offices = clearance.offices;
    const cleared = offices.filter(office => office.status === "CLEARED").length;
    const percentage = offices.length ? Math.round(cleared / offices.length * 100) : 0;
    setText("progressText", cleared + " of " + offices.length + " offices cleared");
    setProgress(
        document.querySelector("#progressBar"),
        document.querySelector("#progressFill"),
        percentage
    );
}

export function resetSummary() {
    setStatus(document.querySelector("#overallStatus"), "Unavailable");
    setText("progressText", "Awaiting clearance data");
    setProgress(
        document.querySelector("#progressBar"),
        document.querySelector("#progressFill"),
        0
    );
}

import { getImportHistory, getAuditLogs } from "../../../services/admin.js";
import { formatDate, formatDaysRemaining } from "../../../utils/format.js";
import { startPage, currentPeriod, setText, message, renderRows, handleError, isPageVisible } from "./admin-page.js";

const refresh = document.querySelector("#refreshBtn");
const importFields = ["office", "filename", "accepted_count", "rejected_count", "@processed_at"];
const auditFields = ["username", "office", "action", "@created_at"];

async function load() {
    refresh.disabled = true;
    message("Loading dashboard...");
    for (const id of ["periodName", "deadline", "daysRemaining"]) setText(id, "—");
    for (const id of ["periodStatus", "importInfo", "auditInfo"]) setText(id, "");
    renderRows("recentImports", [], importFields);
    renderRows("recentAudit", [], auditFields);
    try {
        const period = await currentPeriod();
        if (period) {
            setText("periodName", period.name);
            setText("deadline", formatDate(period.deadline));
            setText("daysRemaining", formatDaysRemaining(period.days_remaining));
            setText("periodStatus", period.is_open ? "Clearance period is open." : "Clearance deadline has passed.");
        } else {
            setText("periodStatus", "No clearance period has started.");
        }
        const imports = await getImportHistory(5, 0);
        renderRows("recentImports", imports, importFields);
        setText("importInfo", imports.length ? "Latest " + imports.length + " batches" : "No import batches yet.");
        const audit = await getAuditLogs(5, 0);
        renderRows("recentAudit", audit, auditFields);
        setText("auditInfo", audit.length ? "Latest " + audit.length + " entries" : "No audit entries yet.");
        message("Dashboard is up to date.");
    } catch (error) {
        handleError(error);
    } finally {
        if (isPageVisible()) refresh.disabled = false;
    }
}

startPage(async () => {
    refresh.addEventListener("click", load);
    await load();
});

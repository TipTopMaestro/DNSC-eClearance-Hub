import { getImportHistory, getAuditLogs } from "../../../services/admin.js";
import { formatDate, formatDaysRemaining } from "../../../utils/format.js";
import { startPage, currentPeriod, setText, message, renderRows, renderTableState, handleError, isPageVisible } from "./admin-page.js";

const refresh = document.querySelector("#refreshBtn");
const importFields = ["office", "filename", "accepted_count", "rejected_count", "@processed_at"];
const auditFields = ["username", "office", "action", "@created_at"];

async function load() {
    refresh.disabled = true;
    message("Loading dashboard...");
    for (const id of ["periodName", "deadline", "daysRemaining"]) setText(id, "—");
    for (const id of ["periodStatus", "importInfo", "auditInfo"]) setText(id, "");
    renderTableState("recentImports", "Loading recent imports…", importFields, "loading");
    renderTableState("recentAudit", "Loading recent audit entries…", auditFields, "loading");
    let importsLoaded = false;
    let auditLoaded = false;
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
        if (!Array.isArray(imports)) throw new Error("Unexpected import history response.");
        if (imports.length) {
            renderRows("recentImports", imports, importFields);
            setText("importInfo", "Latest " + imports.length + " batches");
        } else {
            renderTableState("recentImports", "No import batches yet.", importFields);
        }
        importsLoaded = true;
        const audit = await getAuditLogs(5, 0);
        if (!Array.isArray(audit)) throw new Error("Unexpected audit history response.");
        if (audit.length) {
            renderRows("recentAudit", audit, auditFields);
            setText("auditInfo", "Latest " + audit.length + " entries");
        } else {
            renderTableState("recentAudit", "No audit entries yet.", auditFields);
        }
        auditLoaded = true;
        message("Dashboard is up to date.");
    } catch (error) {
        if (!importsLoaded) {
            renderTableState(
                "recentImports",
                "Import history could not be loaded.",
                importFields,
                "error"
            );
        }
        if (!auditLoaded) {
            renderTableState(
                "recentAudit",
                "Audit history could not be loaded.",
                auditFields,
                "error"
            );
        }
        handleError(error);
    } finally {
        if (isPageVisible()) refresh.disabled = false;
    }
}

startPage(async () => {
    refresh.addEventListener("click", load);
    await load();
});

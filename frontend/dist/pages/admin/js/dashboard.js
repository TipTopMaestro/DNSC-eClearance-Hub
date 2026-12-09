import { getImportHistory, getAuditLogs } from "../../../services/admin.js";
import { formatDate, formatDaysRemaining } from "../../../utils/format.js";
import { loadSection } from "../../../core/page-state.js";
import { startPage, currentPeriod, setText, message, renderRows, renderTableState, handleError, isPageVisible } from "./admin-page.js";

const refresh = document.querySelector("#refreshBtn");
const importFields = ["office", "filename", "accepted_count", "rejected_count", "@processed_at"];
const auditFields = ["username", "office", "action", "@created_at"];

async function loadPeriod() {
    for (const id of ["periodName", "deadline", "daysRemaining"]) setText(id, "—");
    setText("periodStatus", "");
    const period = await currentPeriod();
    if (period) {
        setText("periodName", period.name);
        setText("deadline", formatDate(period.deadline));
        setText("daysRemaining", formatDaysRemaining(period.days_remaining));
        setText("periodStatus", period.is_open ? "Clearance period is open." : "Clearance deadline has passed.");
    } else {
        setText("periodStatus", "No clearance period has started.");
    }
    return true;
}

async function loadHistory({ id, fields, fetchRows, loading, empty, onLoad }) {
    renderTableState(id, loading, fields, "loading");
    try {
        const rows = await fetchRows(5, 0);
        if (!Array.isArray(rows)) throw new Error("Unexpected history response.");
        if (rows.length) {
            renderRows(id, rows, fields);
            onLoad(rows.length);
        } else {
            renderTableState(id, empty, fields);
        }
        return true;
    } catch (error) {
        handleError(error, text => renderTableState(id, text, fields, "error"));
        return false;
    }
}

async function load() {
    refresh.disabled = true;
    message("");
    setText("importInfo", "");
    setText("auditInfo", "");
    try {
        const results = await Promise.all([
            loadSection(["period-section", "deadline-section"], loadPeriod, text => setText("periodStatus", text)),
            loadHistory({
                id: "recentImports", fields: importFields, fetchRows: getImportHistory,
                loading: "Loading recent imports…", empty: "No import batches yet.",
                onLoad: count => setText("importInfo", `Latest ${count} batches`)
            }),
            loadHistory({
                id: "recentAudit", fields: auditFields, fetchRows: getAuditLogs,
                loading: "Loading recent audit entries…", empty: "No audit entries yet.",
                onLoad: count => setText("auditInfo", `Latest ${count} entries`)
            })
        ]);
        if (results.every(Boolean)) message("Dashboard is up to date.");
    } finally {
        if (isPageVisible()) refresh.disabled = false;
    }
}

startPage(async () => {
    refresh.addEventListener("click", load);
    await load();
});

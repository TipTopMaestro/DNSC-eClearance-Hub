import { dashboardReady, showPortal } from "../../../core/portal.js";
import { handlePageError, isPageVisible } from "../../../core/page-state.js";

export { setText } from "../../../utils/dom.js";
export { setStatus } from "../../../components/ui/status.js";
export { loadSection } from "../../../core/page-state.js";
export { currentPeriod } from "../../../services/common.js";
export { loadClearance, renderSummary, resetSummary } from "../../../features/clearance/clearance-summary.js";

export function handleError(error, element) {
    handlePageError(error, text => { element.textContent = text; });
}

export async function initializePage(load) {
    const user = await dashboardReady;
    if (!user) return;

    const button = document.querySelector("#refreshBtn");
    const message = document.querySelector("#studentMessage");

    async function refresh() {
        button.disabled = true;
        message.textContent = "";
        try {
            const available = await load();
            if (isPageVisible() && available !== undefined) {
                message.textContent = available
                    ? "Information is up to date."
                    : "No clearance period has started.";
            }
        } catch (error) {
            handleError(error, message);
        } finally {
            if (isPageVisible()) button.disabled = false;
        }
    }

    button.addEventListener("click", refresh);
    showPortal();
    await refresh();
}

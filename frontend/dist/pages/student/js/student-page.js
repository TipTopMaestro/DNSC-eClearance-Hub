import { dashboardReady, finishPortalLoading } from "../../../core/portal.js";
import { handlePageError, isPageVisible } from "../../../core/page-state.js";

export { setText } from "../../../utils/dom.js";
export { setStatus } from "../../../components/ui/status.js";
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
        message.textContent = "Loading...";
        try {
            const available = await load();
            message.textContent = available === false
                ? "No clearance period has started."
                : "Information is up to date.";
        } catch (error) {
            handleError(error, message);
        } finally {
            if (isPageVisible()) button.disabled = false;
        }
    }

    button.addEventListener("click", refresh);
    try {
        await refresh();
    } finally {
        finishPortalLoading();
    }
}

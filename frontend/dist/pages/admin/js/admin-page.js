import { dashboardReady, finishPortalLoading } from "../../../core/portal.js";
import { handlePageError } from "../../../core/page-state.js";
import { setText } from "../../../utils/dom.js";

export { isPageVisible } from "../../../core/page-state.js";
export { setText };
export { currentPeriod } from "../../../services/common.js";
export {
    renderRows,
    renderTableState
} from "../../../components/ui/table.js";

export function message(text) {
    setText("adminMessage", text);
}

export function handleError(error, notify = message) {
    handlePageError(error, notify);
}

export async function startPage(init) {
    const user = await dashboardReady;
    if (!user) return;
    try {
        await init(user);
    } catch (error) {
        handleError(error);
    } finally {
        finishPortalLoading();
    }
}

import { dashboardReady, finishPortalLoading } from "../../../core/portal.js";
import { redirectToForbidden } from "../../../core/navigation.js";
import { handlePageError } from "../../../core/page-state.js";
import { setText } from "../../../utils/dom.js";

export { isPageVisible } from "../../../core/page-state.js";
export { setText };
export { currentPeriod } from "../../../services/common.js";
export { formatDateTime } from "../../../utils/format.js";

export function message(text) {
  setText("staffMessage", text);
}

export function handleError(error, notify = message) {
  handlePageError(error, notify);
}

export async function startPage(
  init,
  { registrarOnly = false, importOnly = false } = {},
) {
  const user = await dashboardReady;
  if (!user) return;

  const canImport = ["LIBRARY", "ACCOUNTING"].includes(user.office);

  if (
    !["REGISTRAR", "LIBRARY", "ACCOUNTING", "STUDENT_AFFAIRS"].includes(
      user.office,
    ) ||
    (registrarOnly && user.office !== "REGISTRAR") ||
    (importOnly && !canImport)
  ) {
    document.querySelector("#dashboard").hidden = true;

    redirectToForbidden();
    return;
  }

  try {
    await init(user);
  } catch (error) {
    handleError(error);
  } finally {
    finishPortalLoading();
  }
}

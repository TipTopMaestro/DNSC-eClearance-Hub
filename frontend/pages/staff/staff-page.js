import { dashboardReady } from "../../shared/dashboard.js";
import {
  redirectToLogin,
  redirectToForbidden,
} from "../../shared/navigation.js";
import { getCurrentPeriod } from "../../services/common.js";

export function setText(id, value) {
  document.getElementById(id).textContent = value ?? "—";
}

export function message(text) {
  setText("staffMessage", text);
}

export function handleError(error) {
  if (error.status === 401 || error.status === 403) {
    document.querySelector("#dashboard").hidden = true;
    if (error.status === 401) redirectToLogin();
    else redirectToForbidden();
    return;
  }
  message(error.message || "Unable to complete the request.");
}

export function isPageVisible() {
  return !document.querySelector("#dashboard").hidden;
}

export async function currentPeriod() {
  try {
    return await getCurrentPeriod();
  } catch (error) {
    if (error.status === 404) return null;
    throw error;
  }
}

export function formatDateTime(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return (
    date.toLocaleString("en-PH", { timeZone: "Asia/Manila" }) + " (PH time)"
  );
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

  if (canImport) {
    for (const element of document.querySelectorAll("[data-import-only]")) {
      element.hidden = false;
    }
  }

  try {
    await init(user);
  } catch (error) {
    handleError(error);
  }
}

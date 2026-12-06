import { redirectToForbidden, redirectToLogin } from "./navigation.js";

export function isPageVisible() {
    return !document.querySelector("#dashboard").hidden;
}

export function handlePageError(error, notify) {
    if (error.status === 401 || error.status === 403) {
        document.querySelector("#dashboard").hidden = true;
        if (error.status === 401) redirectToLogin();
        else redirectToForbidden();
        return;
    }
    notify(error.message || "Unable to complete the request.");
}

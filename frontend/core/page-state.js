import { redirectToForbidden, redirectToLogin } from "./navigation.js";

export function isPageVisible() {
    return !document.querySelector("#dashboard").hidden;
}

export async function loadSection(ids, load, notify) {
    const sections = ids.map(id => document.getElementById(id));
    for (const section of sections) section.setAttribute("aria-busy", "true");
    try {
        return await load();
    } catch (error) {
        handlePageError(error, notify);
    } finally {
        for (const section of sections) section.removeAttribute("aria-busy");
    }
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

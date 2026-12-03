
import { requireRole } from "./auth.js";


const ROLE_DASHBOARDS = {
    STUDENT: "../pages/student/dashboard.html",
    STAFF: "../pages/staff/dashboard.html",
    ADMIN: "../pages/admin/dashboard.html"
};


function navigate(path) {
    const url = new URL(path, import.meta.url);

    window.location.replace(url.href);
}


export function redirectToLogin() {
    navigate("../login.html");
}


export function redirectToForbidden() {
    navigate("../forbidden.html");
}


export function redirectToDashboard(role) {
    if (!Object.prototype.hasOwnProperty.call(ROLE_DASHBOARDS, role)) {
        redirectToForbidden();
        return;
    }

    navigate(ROLE_DASHBOARDS[role]);
}


export async function protectPage(...allowedRoles) {
    try {
        return await requireRole(...allowedRoles);

    } catch (error) {
        if (error.status === 401) {
            redirectToLogin();
            return null;
        }

        if (error.status === 403) {
            redirectToForbidden();
            return null;
        }

        throw error;
    }
}

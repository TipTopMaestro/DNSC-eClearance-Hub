
import {
    apiRequest,
    ApiError,
    getToken,
    setToken,
    clearToken
} from "./api.js";


export async function login(username, password) {
    const result = await apiRequest("/auth/login", {
        method: "POST",
        auth: false,
        body: {
            username,
            password
        }
    });

    if (
        typeof result.access_token !== "string" ||
        !result.access_token
    ) {
        throw new ApiError(
            "Invalid login response."
        );
    }

    setToken(result.access_token);
}


export async function getCurrentUser() {
    return apiRequest("/auth/me");
}


export async function logout() {
    try {
        if (getToken()) {
            await apiRequest("/auth/logout", {
                method: "POST"
            });
        }
    } finally {
        clearToken();
    }
}


export function isAuthenticated() {
    return Boolean(getToken());
}


export async function requireRole(...allowedRoles) {
    const user = await getCurrentUser();

    if (!allowedRoles.includes(user.role)) {
        throw new ApiError(
            "You do not have permission to access this page.",
            403
        );
    }

    return user;
}

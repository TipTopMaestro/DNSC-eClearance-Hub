import {
    API_BASE_URL,
    TOKEN_KEY
} from "./config.js";

export class ApiError extends Error {
    constructor(message, status = 0, data = null) {
        super(message);

        this.name = "ApiError";
        this.status = status;
        this.data = data;
    }
}


export function getToken() {
    return sessionStorage.getItem(TOKEN_KEY);
}


export function setToken(token) {
    sessionStorage.setItem(TOKEN_KEY, token);
}


export function clearToken() {
    sessionStorage.removeItem(TOKEN_KEY);
}


export async function apiRequest(
    endpoint,
    {
        method = "GET",
        body = undefined,
        auth = true
    } = {}
) {
    const headers = {
        Accept: "application/json"
    };

    // 1. Attach the bearer token when required.
    const token = auth ? getToken() : null;

    if (auth) {
        if (!token) {
            throw new ApiError(
                "Please log in first.",
                401
            );
        }

        headers.Authorization = `Bearer ${token}`;
    }

    // 2. Prepare JSON request bodies.
    if (body !== undefined) {
        headers["Content-Type"] = "application/json";
    }

    // 3. Send the HTTP request.
    let response;

    try {
        response = await fetch(
            `${API_BASE_URL}${endpoint}`,
            {
                method,
                headers,
                body: body !== undefined
                    ? JSON.stringify(body)
                    : undefined,
                cache: "no-store",
                credentials: "omit",
                redirect: "error"
            }
        );
    } catch {
        throw new ApiError(
            "Unable to connect to the server.",
            0
        );
    }

    // 4. Read the JSON response.
    const data = await response.json()
        .catch(() => null);

    // 5. Handle HTTP errors.
    if (!response.ok) {
        if (
            response.status === 401 &&
            auth &&
            getToken() === token
        ) {
            clearToken();
        }

        const message = response.status >= 500
            ? "A server error occurred. Please try again."
            : typeof data?.detail === "string"
                ? data.detail
                : "The request could not be completed.";

        throw new ApiError(
            message,
            response.status,
            data
        );
    }

    if (data === null && response.status !== 204) {
        throw new ApiError(
            "Unexpected response from the server.",
            response.status
        );
    }

    // 6. Return successful response data.
    return data;
}

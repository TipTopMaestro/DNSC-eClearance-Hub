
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
        auth = true,
        responseType = "json"
    } = {}
) {
    const headers = {
        Accept: responseType === "blob"
            ? "*/*"
            : "application/json"
    };

    // 1. Attach the bearer token.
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

    // 2. Prepare JSON or binary request bodies.
    const isBinary = body instanceof Blob;

    if (body !== undefined) {
    headers["Content-Type"] = isBinary
        ? "application/octet-stream"
        : "application/json";
    }

    // 3. Send the HTTP request.
    let response;

    try {
        response = await fetch(
            `${API_BASE_URL}${endpoint}`,
            {
                method,
                headers,
                body: isBinary
                    ? body
                    : body !== undefined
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

    // 4. Handle HTTP errors first.
    if (!response.ok) {
        const data = await response.json()
            .catch(() => null);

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

    // 5. Handle responses without content.
    if (response.status === 204) {
        return null;
    }

    // 6. Handle downloadable files.
    if (responseType === "blob") {
        return await response.blob();
    }

    // 7. Handle ordinary JSON responses.
    const data = await response.json()
        .catch(() => null);

    if (data === null) {
        throw new ApiError(
            "Unexpected response from the server.",
            response.status
        );
    }

    return data;
}

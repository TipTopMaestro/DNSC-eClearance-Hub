
import {
    API_BASE_URL,
    TOKEN_KEY
} from "./config.js";

const READ_TIMEOUT_MS = 12_000;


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

function checkReadTimeout(signal) {
    if (signal?.aborted) {
        throw new ApiError("The server took too long to respond.");
    }
}

async function readJson(response, signal) {
    const parsed = response.json().catch(() => null);
    if (!signal) return parsed;
    if (signal.aborted) return null;

    let onAbort;
    const timedOut = new Promise(resolve => {
        onAbort = () => resolve(null);
        signal.addEventListener("abort", onAbort, { once: true });
    });

    try {
        return await Promise.race([parsed, timedOut]);
    } finally {
        signal.removeEventListener("abort", onAbort);
    }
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

    
    // 2. Prepare JSON or multipart request bodies.
    const isFormData = body instanceof FormData;

    if (body !== undefined && !isFormData) {
        headers["Content-Type"] = "application/json";
    }

    const requestBody = isFormData
        ? body
        : body !== undefined
            ? JSON.stringify(body)
            : undefined;


    // 3. Send the HTTP request.
    let response;
    const signal = method === "GET" && responseType === "json"
        ? AbortSignal.timeout(READ_TIMEOUT_MS)
        : undefined;

    try {
        response = await fetch(
            `${API_BASE_URL}${endpoint}`,
            {
                method,
                headers,
                body: requestBody,
                signal,
                cache: "no-store",
                credentials: "omit",
                redirect: "error"
            }
        );

    } catch {
        checkReadTimeout(signal);
        throw new ApiError(
            "Unable to connect to the server.",
            0
        );
    }

    // 4. Handle HTTP errors first.
    if (!response.ok) {
        const data = await readJson(response, signal);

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
    const data = await readJson(response, signal);

    if (data === null) {
        checkReadTimeout(signal);
        throw new ApiError(
            "Unexpected response from the server.",
            response.status
        );
    }

    return data;
}


const isLocal = [
    "localhost",
    "127.0.0.1"
].includes(window.location.hostname);

export const API_BASE_URL = isLocal

    ? "http://127.0.0.1:8000/api/v1"

    : "https://dnsc-eclearance-hub-production.up.railway.app/api/v1";

export const TOKEN_KEY = "dnsc_access_token";

import {
    apiRequest
} from "../core/api.js";


export function getCurrentPeriod() {
    return apiRequest("/deadlines/current");
}


export function verifyClearanceSlip(token) {
    return apiRequest("/slips/verify", {
        method: "POST",
        body: {
            token: token.trim()
        }
    });
}

export async function currentPeriod() {
    try {
        return await getCurrentPeriod();
    } catch (error) {
        if (error.status === 404) return null;
        throw error;
    }
}

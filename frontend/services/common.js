import {
    apiRequest
} from "../shared/api.js";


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

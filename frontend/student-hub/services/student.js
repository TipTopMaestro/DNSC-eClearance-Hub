import {
    apiRequest
} from "../../shared/api.js";


export function getStudentProfile() {
    return apiRequest("/students/me");
}


export function getCurrentPeriod() {
    return apiRequest("/deadlines/current");
}


export function getMyClearance(periodId) {
    const params = new URLSearchParams({
        period_id: String(periodId)
    });

    return apiRequest(
        `/clearance/me?${params}`
    );
}


export function generateClearanceSlip(periodId) {
    return apiRequest("/slips", {
        method: "POST",
        body: {
            period_id: periodId
        }
    });
}

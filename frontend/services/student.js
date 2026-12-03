
import {
    apiRequest
} from "../shared/api.js";


// Preserve compatibility with existing student pages.
export {
    getCurrentPeriod
} from "./common.js";


export function getStudentProfile() {
    return apiRequest("/students/me");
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


import {
    apiRequest
} from "../shared/api.js";


export function getStudents() {
    return apiRequest("/staff/students");
}


export function getOfficeClearance(
    studentId,
    periodId
) {
    const params = new URLSearchParams({
        period_id: String(periodId)
    });

    const id = encodeURIComponent(studentId);

    return apiRequest(
        `/staff/clearance/${id}?${params}`
    );
}


export function updateOfficeClearance(
    studentId,
    periodId,
    body
) {
    const params = new URLSearchParams({
        period_id: String(periodId)
    });

    const id = encodeURIComponent(studentId);

    return apiRequest(
        `/staff/clearance/${id}?${params}`,
        {
            method: "PATCH",
            body
        }
    );
}


export function uploadOfficeImport(
    file,
    periodId
) {
    const params = new URLSearchParams({
        period_id: String(periodId),
        filename: file.name
    });

    return apiRequest(
        `/staff/imports?${params}`,
        {
            method: "POST",
            body: file
        }
    );
}

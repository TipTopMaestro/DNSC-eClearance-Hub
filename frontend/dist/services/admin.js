
import {
    apiRequest
} from "../core/api.js";


function paginationParams(limit, offset) {
    return new URLSearchParams({
        limit: String(limit),
        offset: String(offset)
    });
}


// Registrar synchronization.
export function syncRegistrar() {
    return apiRequest("/admin/sync/registrar", {
        method: "POST"
    });
}


export function getRegistrarSyncRuns(before = null) {
    const query = before === null ? "" : `?${new URLSearchParams({ before })}`;
    return apiRequest(`/admin/sync/registrar${query}`);
}


// Rejected Registrar records.
export function getRegistrarRejections(
    syncId,
    limit = 100,
    offset = 0
) {
    const params = paginationParams(limit, offset);

    const id = encodeURIComponent(syncId);

    return apiRequest(
        `/admin/sync/registrar/${id}/rejections?${params}`
    );
}


// Create a clearance period.
export function createClearancePeriod(body) {
    return apiRequest("/admin/periods", {
        method: "POST",
        body
    });
}


export function getClearancePeriods() {
    return apiRequest("/admin/periods");
}


export function updateClearancePeriod(
    periodId,
    body
) {
    const id = encodeURIComponent(periodId);

    return apiRequest(
        `/admin/periods/${id}`,
        {
            method: "PATCH",
            body
        }
    );
}



// Library and Accounting import history.
export function getImportHistory(
    limit = 100,
    offset = 0
) {
    const params = paginationParams(limit, offset);

    return apiRequest(
        `/admin/imports?${params}`
    );
}


// Rejected import records.
export function getRejectionLogs(
    limit = 100,
    offset = 0
) {
    const params = paginationParams(limit, offset);

    return apiRequest(
        `/admin/rejections?${params}`
    );
}


// Manual clearance audit logs.
export function getAuditLogs(
    limit = 100,
    offset = 0
) {
    const params = paginationParams(limit, offset);

    return apiRequest(
        `/admin/audit?${params}`
    );
}

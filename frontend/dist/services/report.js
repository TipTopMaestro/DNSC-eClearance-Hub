
import {
    apiRequest
} from "../core/api.js";


const REPORT_FORMATS = [
    "csv",
    "json",
    "xml"
];

export function getReportPeriods() {
    return apiRequest("/reports/clearance/periods");
}

export async function downloadClearanceReport(
    periodId,
    format = "csv"
) {
    if (!REPORT_FORMATS.includes(format)) {
        throw new Error("Unsupported report format.");
    }

    if (
        !Number.isInteger(periodId) ||
        periodId <= 0
    ) {
        throw new Error("Invalid clearance period.");
    }

    const params = new URLSearchParams({
        period_id: String(periodId),
        format
    });

    // Retrieve the authenticated report as a file.
    const blob = await apiRequest(
        `/reports/clearance?${params}`,
        {
            responseType: "blob"
        }
    );

    // Create a temporary browser URL.
    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download =
        `clearance-period-${periodId}.${format}`;

    document.body.appendChild(link);

    try {
        link.click();
    } finally {
        link.remove();

        // Release the temporary URL after the
        // browser has had time to start the download.
        window.setTimeout(() => {
            URL.revokeObjectURL(url);
        }, 1000);
    }
}

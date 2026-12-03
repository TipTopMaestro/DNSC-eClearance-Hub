export function formatDate(value) {
    if (typeof value !== "string" || !value) return "—";
    const date = new Date(value + "T00:00:00Z");
    if (Number.isNaN(date.getTime())) return value;
    return date.toLocaleDateString("en-PH", {
        timeZone: "UTC",
        day: "numeric",
        month: "short",
        year: "numeric"
    });
}

export function formatDaysRemaining(days) {
    if (!Number.isInteger(days) || days < 0) return "—";
    return days + " calendar " + (days === 1 ? "day" : "days") + " remaining";
}

export function formatDateTime(value) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleString("en-PH", { timeZone: "Asia/Manila" }) + " (PH time)";
}

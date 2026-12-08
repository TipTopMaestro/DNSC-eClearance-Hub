import { formatDateTime } from "../../utils/format.js";
import { setStatus } from "./status.js";

const STATUS_FIELDS = new Set(["status", "old_status", "new_status"]);

export function renderRows(id, rows, fields) {
    const body = document.getElementById(id);
    body.replaceChildren();

    const tableRegion = body.closest(".table-scroll");
    if (tableRegion) tableRegion.setAttribute("aria-busy", "false");

    for (const record of rows) {
        const row = document.createElement("tr");
        for (const field of fields) {
            const cell = document.createElement("td");
            const value = field.startsWith("@")
                ? formatDateTime(record[field.slice(1)])
                : record[field];

            if (
                STATUS_FIELDS.has(field) &&
                typeof value === "string" &&
                value
            ) {
                const badge = document.createElement("span");
                setStatus(badge, value);
                cell.append(badge);
            } else {
                cell.textContent = value ?? "—";
            }

            row.append(cell);
        }
        body.append(row);
    }
}

export function renderTableState(id, text, fields, state = "empty") {
    const body = document.getElementById(id);
    body.replaceChildren();

    const row = document.createElement("tr");
    row.className = "table-state-row";

    const cell = document.createElement("td");
    cell.className = `table-state table-state-${state}`;
    cell.colSpan = Math.max(fields.length, 1);
    cell.setAttribute("aria-live", "polite");
    const message = document.createElement("span");
    message.className = "table-state-message";
    message.textContent = text;
    cell.append(message);

    row.append(cell);
    body.append(row);

    const tableRegion = body.closest(".table-scroll");
    if (tableRegion) {
        tableRegion.setAttribute("aria-busy", String(state === "loading"));
    }
}

import { formatDateTime } from "../../utils/format.js";

export function renderRows(id, rows, fields) {
    const body = document.getElementById(id);
    body.replaceChildren();
    for (const record of rows) {
        const row = document.createElement("tr");
        for (const field of fields) {
            const cell = document.createElement("td");
            cell.textContent = field.startsWith("@")
                ? formatDateTime(record[field.slice(1)])
                : record[field] ?? "—";
            row.append(cell);
        }
        body.append(row);
    }
}

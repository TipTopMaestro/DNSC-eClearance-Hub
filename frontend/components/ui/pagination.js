import { renderRows, renderTableState } from "./table.js";
import { setText } from "../../utils/dom.js";
import { isPageVisible } from "../../core/page-state.js";

// Request one extra row to determine whether another page exists.
// No invented total counts; the backend supports up to 100 rows per request.
const PAGE_SIZE = 20;

export function createHistoryPager({
    fetchRows,
    fields,
    message,
    handleError,
    onBusy = () => {},
    emptyMessage = "No records to display."
}) {
    const previous = document.querySelector("#prevBtn");
    const next = document.querySelector("#nextBtn");
    const refresh = document.querySelector("#refreshBtn");
    let offset = 0;
    let active = false;
    let busy = false;
    let hasNext = false;
    let loaded = false;

    function controls() {
        const disabled = busy || !active || !isPageVisible();
        previous.disabled = disabled || offset === 0;
        next.disabled = disabled || !loaded || !hasNext;
        refresh.disabled = disabled;
    }

    async function load(target) {
        if (busy || !active || !isPageVisible()) return;
        busy = true;
        loaded = false;
        hasNext = false;
        offset = target;
        controls();
        onBusy(true);
        renderTableState("historyRows", "Loading records…", fields, "loading");
        setText("pageInfo", "");
        message("Loading records...");
        try {
            const records = await fetchRows(PAGE_SIZE + 1, offset);
            if (!Array.isArray(records)) throw new Error("Unexpected history response.");
            const rows = records.slice(0, PAGE_SIZE);
            hasNext = records.length > PAGE_SIZE;
            if (rows.length) {
                renderRows("historyRows", rows, fields);
                setText(
                    "pageInfo",
                    "Showing records " + (offset + 1) + "–" + (offset + rows.length)
                );
            } else {
                renderTableState("historyRows", "No records on this page.", fields);
                setText("pageInfo", "");
            }
            loaded = true;
            message(rows.length ? "Records loaded." : "No records on this page.");
        } catch (error) {
            renderTableState(
                "historyRows",
                "Records could not be loaded. Use Refresh to retry.",
                fields,
                "error"
            );
            handleError(error, message);
        } finally {
            busy = false;
            controls();
            onBusy(false);
        }
    }

    previous.addEventListener("click", () => load(Math.max(0, offset - PAGE_SIZE)));
    next.addEventListener("click", () => load(offset + PAGE_SIZE));
    refresh.addEventListener("click", () => load(offset));
    renderTableState("historyRows", emptyMessage, fields);
    controls();

    return {
        reset() {
            if (busy) return;
            active = true;
            return load(0);
        },
        clear() {
            if (busy) return;
            active = false;
            loaded = false;
            hasNext = false;
            offset = 0;
            renderTableState("historyRows", emptyMessage, fields);
            setText("pageInfo", "");
            controls();
        }
    };
}

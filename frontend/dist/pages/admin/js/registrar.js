import { syncRegistrar, getRegistrarSyncRuns, getRegistrarRejections } from "../../../services/admin.js";
import { startPage, setText, message, handleError, isPageVisible } from "./admin-page.js";
import { createHistoryPager } from "../../../components/ui/pagination.js";
import { showNotification } from "../../../components/ui/notification.js";
import { formatDateTime } from "../../../utils/format.js";

const syncButton = document.querySelector("#syncBtn");
const form = document.querySelector("#lookupForm");
const runSelect = document.querySelector("#runId");
const placeholder = runSelect.options[0];
const lookupButton = document.querySelector("#lookupBtn");
const olderRunsButton = document.querySelector("#olderRunsBtn");
const result = document.querySelector("#syncResult");
const knownRunIds = new Set();
let selectedRun = null;
let nextRunBefore = null;
let syncing = false;
let loading = false;
let listingRuns = false;

function lookupMessage(text) {
    setText("lookupMessage", text);
}

function controls() {
    const disabled = syncing || loading || listingRuns || !isPageVisible();
    syncButton.disabled = disabled;
    runSelect.disabled = disabled || knownRunIds.size === 0;
    lookupButton.disabled = runSelect.disabled || !runSelect.value;
    olderRunsButton.disabled = disabled;
}

function addRunOption({ sync_id, completed_at, rejected_count }, newest = false) {
    const id = String(sync_id);
    if (knownRunIds.has(id)) return;
    knownRunIds.add(id);
    const label = `Run #${id} — ${formatDateTime(completed_at)} — ${rejected_count} rejected`;
    const option = new Option(label, id);
    if (newest) placeholder.after(option);
    else runSelect.append(option);
    placeholder.textContent = "Choose a synchronization run";
}

async function loadRunOptions() {
    const notify = text => setText("runsMessage", text);
    listingRuns = true;
    controls();
    notify("Loading synchronization runs…");
    try {
        const { items, next_before } = await getRegistrarSyncRuns(nextRunBefore);
        for (const run of items) addRunOption(run);
        nextRunBefore = next_before;
        olderRunsButton.hidden = nextRunBefore === null;
        olderRunsButton.textContent = "Load older runs";
        if (!knownRunIds.size) placeholder.textContent = "No synchronization runs yet";
        notify("");
    } catch (error) {
        handleError(error, notify);
        olderRunsButton.hidden = false;
        olderRunsButton.textContent = "Retry loading runs";
        if (!knownRunIds.size) placeholder.textContent = "Synchronization runs unavailable";
    } finally {
        listingRuns = false;
        controls();
    }
}

startPage(async () => {
    const pager = createHistoryPager({
        handleError,
        fetchRows: async (limit, offset) => {
            const response = await getRegistrarRejections(selectedRun, limit, offset);
            return response.items;
        },
        fields: ["record_number", "reason", "@rejected_at"],
        message: lookupMessage,
        emptyMessage: "Select a synchronization run and load its rejections.",
        onBusy(value) { loading = value; controls(); }
    });

    runSelect.addEventListener("change", () => {
        selectedRun = null;
        pager.clear();
        lookupMessage("");
        controls();
    });

    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (lookupButton.disabled) return;
        selectedRun = runSelect.value;
        await pager.reset();
    });

    olderRunsButton.addEventListener("click", loadRunOptions);

    syncButton.addEventListener("click", async () => {
        if (syncButton.disabled) return;
        syncing = true;
        controls();
        pager.clear();
        selectedRun = null;
        runSelect.value = "";
        result.hidden = true;
        lookupMessage("");
        message("Synchronizing Registrar...");
        try {
            const response = await syncRegistrar();
            setText("syncId", response.sync_id);
            setText("syncMessage", response.message);
            setText("received", response.received);
            setText("accepted", response.accepted);
            setText("rejected", response.rejected);
            result.hidden = false;
            addRunOption({ ...response, rejected_count: response.rejected }, true);
            selectedRun = String(response.sync_id);
            runSelect.value = selectedRun;
            message("Synchronization completed.");
            showNotification(
                "Registrar sync complete: " + response.accepted +
                " accepted, " + response.rejected + " rejected."
            );
            await pager.reset();
        } catch (error) {
            handleError(error);
            if (error.status === 0 && isPageVisible()) {
                document.querySelector("#adminMessage").textContent += " Check the server before retrying; the synchronization may have completed.";
            }
        } finally {
            syncing = false;
            controls();
        }
    });
    await loadRunOptions();
});

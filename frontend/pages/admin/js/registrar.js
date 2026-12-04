import { syncRegistrar, getRegistrarRejections } from "../../../services/admin.js";
import { startPage, setText, message, handleError, isPageVisible } from "./admin-page.js";
import { createHistoryPager } from "../../../components/ui/pagination.js";
import { showNotification } from "../../../components/ui/notification.js";

const syncButton = document.querySelector("#syncBtn");
const form = document.querySelector("#lookupForm");
const runInput = document.querySelector("#runId");
const lookupButton = document.querySelector("#lookupBtn");
const result = document.querySelector("#syncResult");
let selectedRun = null;
let syncing = false;
let loading = false;

function lookupMessage(text) {
    setText("lookupMessage", text);
}

function controls() {
    const disabled = syncing || loading || !isPageVisible();
    syncButton.disabled = disabled;
    runInput.disabled = disabled;
    lookupButton.disabled = disabled;
}

startPage(() => {
    const pager = createHistoryPager({
        handleError,
        fetchRows: async (limit, offset) => {
            const response = await getRegistrarRejections(selectedRun, limit, offset);
            return response.items;
        },
        fields: ["record_number", "reason", "@rejected_at"],
        message: lookupMessage,
        emptyMessage: "Enter a synchronization run ID to view its rejections.",
        onBusy(value) { loading = value; controls(); }
    });

    runInput.addEventListener("input", () => {
        selectedRun = null;
        pager.clear();
        lookupMessage("");
    });

    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (lookupButton.disabled) return;
        const id = Number(runInput.value);
        if (!Number.isSafeInteger(id) || id <= 0) {
            lookupMessage("Enter a positive synchronization run ID.");
            return;
        }
        selectedRun = id;
        await pager.reset();
    });

    syncButton.addEventListener("click", async () => {
        if (syncButton.disabled) return;
        syncing = true;
        controls();
        pager.clear();
        selectedRun = null;
        runInput.value = "";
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
            selectedRun = response.sync_id;
            runInput.value = String(selectedRun);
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
    controls();
});

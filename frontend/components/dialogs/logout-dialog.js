export function bindLogoutDialog(logoutBtn, onConfirm) {
    const logoutDialog = document.createElement("dialog");
    logoutDialog.className = "logout-dialog";
    logoutDialog.setAttribute("aria-labelledby", "logoutDialogTitle");
    logoutDialog.setAttribute("aria-describedby", "logoutDialogDescription");
    logoutDialog.innerHTML = `
        <div class="logout-dialog-content">
            <div class="logout-dialog-heading">
                <div class="logout-dialog-icon" aria-hidden="true">!</div>
                <div>
                    <h2 id="logoutDialogTitle">Log out?</h2>
                    <p id="logoutDialogDescription" class="muted">
                        Are you sure you want to end your session?
                    </p>
                </div>
            </div>
            <p class="message" role="status" data-logout-message></p>
            <div class="logout-dialog-actions">
                <button class="btn btn-outline" type="button" data-cancel-logout autofocus>Stay signed in</button>
                <button class="btn btn-danger" type="button" data-confirm-logout>Log out</button>
            </div>
        </div>
    `;
    document.body.append(logoutDialog);

    const cancelLogoutBtn = logoutDialog.querySelector("[data-cancel-logout]");
    const confirmLogoutBtn = logoutDialog.querySelector("[data-confirm-logout]");

    const status = logoutDialog.querySelector("[data-logout-message]");

    logoutBtn.addEventListener("click", () => {
        logoutDialog.showModal();
    });

    cancelLogoutBtn.addEventListener("click", () => {
        logoutDialog.close();
    });

    logoutDialog.addEventListener("cancel", event => {
        if (cancelLogoutBtn.disabled) event.preventDefault();
    });
    confirmLogoutBtn.addEventListener("click", async () => {
        cancelLogoutBtn.disabled = true;
        confirmLogoutBtn.disabled = true;
        status.textContent = "Logging out...";

        if (await onConfirm() !== false) {
            logoutDialog.close();
            return;
        }

        status.setAttribute("data-error", "");
        status.textContent = "You were signed out on this device, but the server did not confirm logout. Close this dialog to return to sign in.";
        confirmLogoutBtn.hidden = true;
        cancelLogoutBtn.textContent = "Close";
        cancelLogoutBtn.disabled = false;
        cancelLogoutBtn.focus();
    });
}

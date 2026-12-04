export function bindLogoutDialog(logoutBtn, onConfirm) {
    const logoutDialog = document.createElement("dialog");
    logoutDialog.className = "logout-dialog";
    logoutDialog.setAttribute("aria-labelledby", "logoutDialogTitle");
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
            <div class="logout-dialog-actions">
                <button class="btn btn-outline" type="button" data-cancel-logout>Stay signed in</button>
                <button class="btn btn-danger" type="button" data-confirm-logout>Log out</button>
            </div>
        </div>
    `;
    document.body.append(logoutDialog);

    const cancelLogoutBtn = logoutDialog.querySelector("[data-cancel-logout]");
    const confirmLogoutBtn = logoutDialog.querySelector("[data-confirm-logout]");

    logoutBtn.addEventListener("click", () => {
        logoutDialog.showModal();
    });

    cancelLogoutBtn.addEventListener("click", () => {
        logoutDialog.close();
    });

    logoutDialog.addEventListener("cancel", event => {
        event.preventDefault();
        logoutDialog.close();
    });
    confirmLogoutBtn.addEventListener("click", () => {
        logoutDialog.close();
        onConfirm();
    });
}

import { verifyClearanceSlip } from "../../services/common.js";
import { createQrScanner } from "./qr-scanner.js";
import { setStatus } from "../../components/ui/status.js";
import { setText } from "../../utils/dom.js";
import { formatDateTime } from "../../utils/format.js";

export function initializeVerification({ startPage, message, handleError, isPageVisible }) {
    const form = document.querySelector("#verifyForm");
    const token = document.querySelector("#token");
    const submit = document.querySelector("#verifyBtn");
    const clear = document.querySelector("#clearBtn");
    const result = document.querySelector("#verificationResult");
    const details = document.querySelector("#verifiedDetails");
    let scanner = null;

    function resetResult() {
        details.hidden = true;
        for (const id of ["verificationStatus", "verificationReason", "verifiedName", "verifiedId", "verifiedPeriod", "verifiedIssued", "verifiedExpires"]) setText(id, "");
    }

    function setBusy(busy) {
        const disabled = busy || !isPageVisible();

        token.disabled = disabled;
        submit.disabled = disabled;
        clear.disabled = disabled;

        scanner?.setBusy(disabled);
    }

    result.addEventListener("close", () => {
        if (!token.disabled) token.focus();
    });

    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (submit.disabled) return;
        const value = token.value.trim();
        resetResult();
        if (!value || value.length > 128) {
            message("Enter a verification token of 1–128 characters.");
            return;
        }

        setBusy(true);
        message("Verifying clearance slip...");
        try {
            const response = await verifyClearanceSlip(value);
            const status = document.querySelector("#verificationStatus");
            if (response.valid === true) {
                setStatus(status, "VALID");
                setText("verificationReason", "The backend confirmed this clearance slip is valid.");
                setText("verifiedName", response.full_name);
                setText("verifiedId", response.student_id);
                setText("verifiedPeriod", response.period_name);
                setText("verifiedIssued", formatDateTime(response.issued_at));
                setText("verifiedExpires", formatDateTime(response.expires_at));
                details.hidden = false;
            } else if (response.valid === false) {
                setStatus(status, "INVALID");
                setText("verificationReason", response.reason ?? "Clearance slip could not be verified.");
            } else {
                throw new Error("Unexpected verification response.");
            }
            setText("verificationResultIcon", response.valid ? "✓" : "×");
            result.dataset.outcome = response.valid ? "success" : "error";
            if (isPageVisible()) result.showModal();
            message("Verification completed.");
        } catch (error) {
            handleError(error, () => {
                result.dataset.outcome = "error";
                setStatus(document.querySelector("#verificationStatus"), "INVALID");
                setText("verificationStatus", "Verification unavailable");
                setText("verificationResultIcon", "!");
                setText("verificationReason", "We could not check this slip right now. Close this dialog and try again.");
                message("");
                if (isPageVisible()) result.showModal();
            });
        } finally {
            token.value = "";
            setBusy(false);
        }
    });


    startPage(() => {

        scanner = createQrScanner({

            onStart() {
                token.value = "";
                resetResult();
                message("");
            },

            onToken(scannedToken) {
                token.value = scannedToken;

                resetResult();

                message(
                    "QR token captured successfully. " +
                    "Select Verify slip to continue."
                );

                token.focus();
            }
        });


        clear.addEventListener("click", () => {
            scanner?.stop("Scanner cleared.");

            token.value = "";

            resetResult();
            message("");

            token.focus();
        });


        token.addEventListener("input", () => {
            scanner?.stop("Manual token entry.");

            resetResult();
            message("");
        });


        setBusy(false);
    });
}

import { generateClearanceSlip } from "../../../services/student.js";
import { initializePage, setText, setStatus, handleError, loadClearance } from "./student-page.js";

const refreshBtn = document.querySelector("#refreshBtn");
const generateSlipBtn = document.querySelector("#generateSlipBtn");
const printSlipBtn = document.querySelector("#printSlipBtn");
const slipMessage = document.querySelector("#slipMessage");
let currentPeriodId = null;

function clearSlip() {
    document.body.classList.remove("slip-ready");
    document.querySelector("#slipPreview").hidden = true;
    printSlipBtn.hidden = true;
    document.querySelector("#qrCode").removeAttribute("src");
    document.querySelector("#slipToken").value = "";
    for (const id of ["slipName", "slipStudentId", "slipPeriod", "slipExpires"]) setText(id, "");
    slipMessage.textContent = "";
}

function resetEligibility() {
    currentPeriodId = null;
    generateSlipBtn.disabled = true;
    setStatus(document.querySelector("#overallStatus"), "Unavailable");
    setText("periodName", "—");
    setText("slipEligibility", "Clearance must be verified before generating a slip.");
}

async function loadPage() {
    clearSlip();
    resetEligibility();
    const result = await loadClearance();
    if (!result) return false;

    const { period, clearance } = result;
    setText("periodName", period.name);
    setStatus(document.querySelector("#overallStatus"), clearance.overall_status);

    const eligible = clearance.overall_status === "CLEARED";
    currentPeriodId = eligible ? period.period_id : null;
    generateSlipBtn.disabled = !eligible;
    setText("slipEligibility", eligible
        ? "Your clearance is complete. You may generate a signed QR slip."
        : "Resolve all remaining holds before generating a slip.");
    return true;
}

generateSlipBtn.addEventListener("click", async () => {
    if (currentPeriodId === null || generateSlipBtn.disabled) return;

    generateSlipBtn.disabled = true;
    refreshBtn.disabled = true;
    clearSlip();
    slipMessage.textContent = "Generating signed clearance slip...";

    try {
        const slip = await generateClearanceSlip(currentPeriodId);
        if (typeof slip.qr_code !== "string" ||
            !/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(slip.qr_code)) {
            throw new Error("Invalid QR image received.");
        }

        setText("slipName", slip.full_name);
        setText("slipStudentId", slip.student_id);
        setText("slipPeriod", slip.period_name);
        const expiration = new Date(slip.expires_at).toLocaleString("en-PH", {
            timeZone: "Asia/Manila"
        });
        setText("slipExpires", "Expires: " + expiration + " (Philippine time)");
        document.querySelector("#qrCode").src = slip.qr_code;
        document.querySelector("#slipToken").value = slip.token;
        document.querySelector("#slipPreview").hidden = false;
        printSlipBtn.hidden = false;
        document.body.classList.add("slip-ready");
        slipMessage.textContent = "Clearance slip generated successfully.";
    } catch (error) {
        if (error.status === 409) {
            resetEligibility();
            setText("slipEligibility", "Clearance may have changed. Refresh your status.");
        }
        handleError(error, slipMessage);
    } finally {
        if (!document.querySelector("#dashboard").hidden) {
            refreshBtn.disabled = false;
            generateSlipBtn.disabled = currentPeriodId === null;
        }
    }
});

printSlipBtn.addEventListener("click", () => {
    window.print();
});

initializePage(loadPage);

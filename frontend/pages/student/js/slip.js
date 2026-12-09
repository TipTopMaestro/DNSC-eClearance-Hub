import { generateClearanceSlip } from "../../../services/student.js";
import {
    initializePage, setText, setStatus, handleError, currentPeriod, loadSection, loadClearance
} from "./student-page.js";
import { showNotification } from "../../../components/ui/notification.js";

const refreshBtn = document.querySelector("#refreshBtn");
const generateSlipBtn = document.querySelector("#generateSlipBtn");
const printSlipBtn = document.querySelector("#printSlipBtn");
const downloadSlipBtn = document.querySelector("#downloadSlipBtn");
const slipMessage = document.querySelector("#slipMessage");
let currentPeriodId = null;
let currentSlip = null;

function wrapText(context, value, maxWidth) {
    const lines = [];
    let line = "";
    for (const word of String(value ?? "").split(/\s+/)) {
        const nextLine = line ? line + " " + word : word;
        if (context.measureText(nextLine).width <= maxWidth) {
            line = nextLine;
            continue;
        }

        if (line) lines.push(line);
        line = "";
        for (const character of word) {
            if (context.measureText(line + character).width > maxWidth) {
                lines.push(line);
                line = "";
            }
            line += character;
        }
    }
    lines.push(line);
    return lines;
}

function drawLogo(context, image, x, y, size) {
    const scale = size / Math.max(image.naturalWidth, image.naturalHeight);
    const width = image.naturalWidth * scale;
    const height = image.naturalHeight * scale;
    context.drawImage(image, x + (size - width) / 2, y + (size - height) / 2, width, height);
}

function clearSlip() {
    document.body.classList.remove("slip-ready");
    document.querySelector("#slipPreview").hidden = true;
    printSlipBtn.hidden = true;
    downloadSlipBtn.hidden = true;
    document.querySelector("#downloadHint").hidden = true;
    document.querySelector("#qrCode").removeAttribute("src");
    document.querySelector("#slipToken").value = "";
    for (const id of ["slipName", "slipStudentId", "slipPeriod", "slipExpires"]) setText(id, "");
    slipMessage.textContent = "";
    currentSlip = null;
}

function resetEligibility() {
    currentPeriodId = null;
    generateSlipBtn.disabled = true;
    setStatus(document.querySelector("#overallStatus"), "Unavailable");
    setText("periodName", "—");
    setText("slipEligibility", "Clearance must be verified before generating a slip.");
}

async function downloadSlip() {
    const slip = currentSlip;
    if (!slip) return;

    const sealLogo = document.querySelector("#slipBrandLogo");
    const appLogo = document.querySelector("#slipAppLogo");
    const qrCode = document.querySelector("#qrCode");
    await Promise.all([sealLogo.decode(), appLogo.decode(), qrCode.decode()]);
    if (slip !== currentSlip) return;

    const canvas = document.createElement("canvas");
    const context = canvas.getContext("2d");
    if (!context) throw new Error("The slip image could not be prepared for download.");

    const width = 760;
    const margin = 40;
    const contentWidth = width - margin * 2;
    const columnWidth = (contentWidth - 28) / 2;
    const rows = [
        [["Student name", slip.full_name], ["Student ID", slip.student_id]],
        [["Clearance period", slip.period_name], ["Valid until", slip.expiration_label]]
    ];
    context.font = "bold 17px Arial, sans-serif";
    const fields = rows.map(row => row.map(([label, value]) => ({
        label,
        lines: wrapText(context, value, columnWidth)
    })));
    const rowHeights = fields.map(row => 45 + Math.max(...row.map(field => field.lines.length)) * 23);

    context.font = "14px monospace";
    const tokenLines = wrapText(context, slip.token, contentWidth - 28);
    const tokenHeight = 28 + tokenLines.length * 20;

    // Scale the QR code by a whole number of pixels to keep its edges sharp.
    const scale = 2;
    const qrSize = qrCode.naturalWidth * Math.max(1, Math.floor(480 / qrCode.naturalWidth));
    const qrWidth = qrSize / scale;
    const qrHeight = qrCode.naturalHeight * (qrWidth / qrCode.naturalWidth);
    const qrTop = 176 + rowHeights.reduce((total, height) => total + height, 0);
    const tokenTop = qrTop + qrHeight + 108;
    const height = tokenTop + tokenHeight + 74;

    canvas.width = width * scale;
    canvas.height = Math.ceil(height * scale);
    context.scale(scale, scale);
    context.fillStyle = "#fff";
    context.fillRect(0, 0, width, canvas.height / scale);
    context.textBaseline = "top";

    function drawText(value, x, y, font, color = "#173c2c") {
        context.font = font;
        context.fillStyle = color;
        context.fillText(value, x, y);
    }

    drawLogo(context, sealLogo, margin, 34, 64);
    drawLogo(context, appLogo, width - margin - 64, 34, 64);
    drawText("OFFICIAL DIGITAL DOCUMENT", 120, 34, "bold 12px Arial", "#147352");
    drawText("Digital Clearance Slip", 120, 51, "bold 28px Arial");
    drawText("Davao del Norte State College", 120, 85, "16px Arial", "#52665b");
    context.fillStyle = "#dbe5de";
    context.fillRect(margin, 112, contentWidth, 1);
    drawText("Cleared at issuance ? Digitally signed", margin, 133, "bold 16px Arial", "#166534");

    let rowTop = 176;
    fields.forEach((row, index) => {
        row.forEach(({ label, lines }, column) => {
            const x = margin + column * (columnWidth + 28);
            drawText(label.toUpperCase(), x, rowTop, "bold 12px Arial", "#52665b");
            lines.forEach((line, lineIndex) => {
                drawText(line, x, rowTop + 20 + 23 * lineIndex, "bold 17px Arial");
            });
        });
        rowTop += rowHeights[index];
    });

    context.fillStyle = "#f7faf8";
    context.fillRect(margin, qrTop, contentWidth, qrHeight + 62);
    context.imageSmoothingEnabled = false;
    const qrLeft = Math.round((canvas.width - qrSize) / 2) / scale;
    context.drawImage(qrCode, qrLeft, qrTop + 14, qrWidth, qrHeight);
    context.textAlign = "center";
    drawText("Scan the QR code to verify this clearance slip.", width / 2,
        qrTop + qrHeight + 32, "16px Arial", "#52665b");
    context.textAlign = "left";

    drawText("Verification token", margin, tokenTop - 24, "bold 17px Arial");
    context.fillStyle = "#f7faf8";
    context.fillRect(margin, tokenTop, contentWidth, tokenHeight);
    tokenLines.forEach((line, index) => {
        drawText(line, margin + 14, tokenTop + 14 + index * 20, "14px monospace");
    });
    drawText("Present this slip to an authorized office. Validity depends on the verification result.",
        margin, tokenTop + tokenHeight + 19, "16px Arial", "#52665b");

    const png = await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
    if (!png) throw new Error("The PNG clearance slip could not be created.");
    if (slip !== currentSlip) return;

    const safeStudentId = String(slip.student_id ?? "student")
        .replace(/[^A-Za-z0-9._-]/g, "_");
    const url = URL.createObjectURL(png);
    const link = document.createElement("a");
    link.href = url;
    link.download = "clearance-slip-" + safeStudentId + ".png";
    document.body.append(link);
    try {
        link.click();
    } finally {
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
    slipMessage.textContent = "A downloadable copy of your clearance slip is ready.";
    showNotification("Clearance slip downloaded.");
}

async function loadPeriod() {
    const period = await currentPeriod();
    setText("periodName", period?.name ?? "No active period");
    return period;
}

async function loadEligibility(period) {
    const result = await loadClearance(period);
    if (!result) return result === null ? false : undefined;

    const { clearance } = result;
    setStatus(document.querySelector("#overallStatus"), clearance.overall_status);

    const eligible = clearance.overall_status === "CLEARED";
    currentPeriodId = eligible ? result.period.period_id : null;
    generateSlipBtn.disabled = !eligible;
    setText("slipEligibility", eligible
        ? "Your clearance is complete. You may generate a signed QR slip."
        : "Resolve all remaining holds before generating a slip.");
    return true;
}

function loadPage() {
    clearSlip();
    resetEligibility();
    const period = loadSection(["period-context"], loadPeriod,
        () => setText("periodName", "Unavailable"));
    return loadSection(["slip-eligibility", "slip-section"], () => loadEligibility(period),
        text => setText("slipMessage", text));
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
        const expirationLabel = expiration + " (Philippine time)";
        currentSlip = { ...slip, expiration_label: expirationLabel };
        setText("slipExpires", expirationLabel);
        document.querySelector("#qrCode").src = slip.qr_code;
        document.querySelector("#slipToken").value = slip.token;
        const slipPreview = document.querySelector("#slipPreview");
        slipPreview.hidden = false;
        printSlipBtn.hidden = false;
        downloadSlipBtn.hidden = false;
        document.querySelector("#downloadHint").hidden = false;
        document.body.classList.add("slip-ready");
        slipMessage.textContent = "Clearance slip generated successfully.";
        slipPreview.scrollIntoView({
            block: "start",
            behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches
                ? "instant"
                : "smooth"
        });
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

downloadSlipBtn.addEventListener("click", async () => {
    downloadSlipBtn.disabled = true;
    try {
        await downloadSlip();
    } catch (error) {
        handleError(error, slipMessage);
    } finally {
        downloadSlipBtn.disabled = false;
    }
});

initializePage(loadPage);

import { getStudentProfile } from "../../../services/student.js";
import { formatDate, formatDaysRemaining } from "../../../utils/format.js";
import { updateHeaderProfile } from "../../../components/layout/header.js";
import {
    initializePage, setText, currentPeriod, loadSection, loadClearance, resetSummary, renderSummary
} from "./student-page.js";

async function loadProfile() {
    const student = await getStudentProfile();
    const fullName = typeof student.full_name === "string" && student.full_name.trim()
        ? student.full_name.trim()
        : "Student";
    setText("studentName", fullName);
    updateHeaderProfile({
        full_name: fullName,
        role: "STUDENT",
        student_id: student.student_id
    });
    setText("studentId", student.student_id || "—");
    const yearLevels = ["", "First year", "Second year", "Third year", "Fourth year"];
    const yearLevel = Number.isInteger(student.year_level)
        ? yearLevels[student.year_level] || String(student.year_level)
        : "";
    const profileSummary = [student.program, yearLevel]
        .filter(value => typeof value === "string" && value.trim())
        .join(" · ");
    setText("studentSummary", profileSummary);
    return true;
}

async function loadPeriod() {
    setText("periodName", "—");
    setText("deadline", "—");
    setText("daysRemaining", "");
    const period = await currentPeriod();
    if (period) {
        setText("periodName", period.name);
        setText("deadline", formatDate(period.deadline));
        setText("daysRemaining", period.is_open
            ? formatDaysRemaining(period.days_remaining)
            : "Clearance deadline has passed.");
    } else {
        setText("daysRemaining", "No deadline set.");
    }
    return period;
}

function showClearanceError(text) {
    setText("progressText", text);
    setText("slipSummary", "Slip availability could not be checked.");
}

async function loadProgress(period) {
    resetSummary();
    setText("pendingSummary", "");
    setText("slipSummary", "Checking slip availability…");

    const result = await loadClearance(period);
    if (result === undefined) {
        showClearanceError("Clearance progress could not be checked.");
        return;
    }
    if (result === null) {
        setText("progressText", "Progress will appear when a period starts.");
        setText("slipSummary", "Available after a clearance period starts and all offices clear you.");
        return false;
    }

    renderSummary(result.clearance);

    const pendingCount = result.clearance.offices
        .filter(office => office.status !== "CLEARED")
        .length;
    setText("pendingSummary", pendingCount
        ? (pendingCount === 1 ? "1 office needs attention." : `${pendingCount} offices need attention.`)
        : "All office requirements are complete.");
    setText("slipSummary", result.clearance.overall_status === "CLEARED"
        ? "You can generate your signed clearance slip."
        : "Available once all office requirements are cleared.");
    return true;
}

async function loadDashboard() {
    const profile = loadSection(["student-profile", "student-id-fact"], loadProfile,
        text => setText("studentSummary", text));
    const period = loadSection(["period-context", "deadline-section"], loadPeriod,
        text => setText("daysRemaining", text));
    const progress = loadSection(["clearance-progress", "slip-summary"],
        () => loadProgress(period), showClearanceError);

    const [profileLoaded, clearanceAvailable] = await Promise.all([profile, progress]);
    return profileLoaded ? clearanceAvailable : undefined;
}

initializePage(loadDashboard);

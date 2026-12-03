import { getStudentProfile } from "../../../services/student.js";
import { formatDate, formatDaysRemaining } from "../../../utils/format.js";
import { updateHeaderProfile } from "../../../components/layout/header.js";
import { initializePage, setText, loadClearance, resetSummary, renderSummary } from "./student-page.js";

async function loadDashboard() {
    resetSummary();
    setText("studentName", "Student");
    for (const id of ["studentId", "periodName", "deadline", "daysRemaining"]) {
        setText(id, "—");
    }
    setText("pendingSummary", "Awaiting current clearance information.");
    setText("deadlineStatus", "");
    setText("slipSummary", "A current clearance period is needed to check your slip status.");
    setText("studentSummary", "Your profile and current clearance details.");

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
    setText("studentSummary", profileSummary || "Your current clearance details are below.");

    const result = await loadClearance();
    if (!result) {
        setText("pendingSummary", "No active clearance period is available.");
        setText("deadlineStatus", "No current clearance deadline.");
        return false;
    }

    setText("periodName", result.period.name);
    setText("deadline", formatDate(result.period.deadline));
    setText("daysRemaining", result.period.is_open
        ? formatDaysRemaining(result.period.days_remaining)
        : "Clearance deadline has passed.");
    setText("deadlineStatus", result.period.is_open
        ? "Clearance period is open."
        : "Clearance period is closed.");
    renderSummary(result.clearance);

    const pendingCount = result.clearance.offices
        .filter(office => office.status !== "CLEARED")
        .length;
    setText("pendingSummary", pendingCount
        ? pendingCount + " office requirement" + (pendingCount === 1 ? "" : "s") + " need attention."
        : "All required offices have cleared your account.");
    setText("slipSummary", result.clearance.overall_status === "CLEARED"
        ? "Your clearance is marked CLEARED. Open the slip page to check generation and verification details."
        : "Resolve the outstanding office requirements before checking slip generation.");
    return true;
}

initializePage(loadDashboard);

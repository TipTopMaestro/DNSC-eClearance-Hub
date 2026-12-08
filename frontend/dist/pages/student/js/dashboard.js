import { getStudentProfile } from "../../../services/student.js";
import { formatDate, formatDaysRemaining } from "../../../utils/format.js";
import { updateHeaderProfile } from "../../../components/layout/header.js";
import { initializePage, setText, loadClearance, resetSummary, renderSummary } from "./student-page.js";

async function loadDashboard() {
    resetSummary();
    setText("studentName", "Student");
    for (const id of ["studentId", "periodName", "deadline"]) {
        setText(id, "—");
    }
    setText("daysRemaining", "");
    setText("pendingSummary", "");
    setText("slipSummary", "");
    setText("studentSummary", "");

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

    const result = await loadClearance();
    if (!result) {
        setText("progressText", "Progress will appear when a period starts.");
        setText("daysRemaining", "No deadline set.");
        setText("slipSummary", "Available after a clearance period starts and all offices clear you.");
        return false;
    }

    setText("periodName", result.period.name);
    setText("deadline", formatDate(result.period.deadline));
    setText("daysRemaining", result.period.is_open
        ? formatDaysRemaining(result.period.days_remaining)
        : "Clearance deadline has passed.");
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

initializePage(loadDashboard);

import { getStudentProfile } from "../../services/student.js";
import { initializePage, setText, loadClearance, resetSummary, renderSummary } from "./student-page.js";

async function loadDashboard() {
    resetSummary();
    setText("studentName", "Student");
    for (const id of ["studentId", "program", "yearLevel", "periodName"]) {
        setText(id, "—");
    }

    const student = await getStudentProfile();
    setText("studentName", student.full_name);
    setText("studentId", student.student_id);
    setText("program", student.program);
    setText("yearLevel", student.year_level);

    const result = await loadClearance();
    if (!result) return false;
    setText("periodName", result.period.name);
    renderSummary(result.clearance);
    return true;
}

initializePage(loadDashboard);

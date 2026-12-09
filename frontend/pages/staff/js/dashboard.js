import { getStudents } from "../../../services/staff.js";
import { formatDate, formatDaysRemaining } from "../../../utils/format.js";
import { loadSection } from "../../../core/page-state.js";
import { startPage, setText, message, currentPeriod, isPageVisible } from "./staff-page.js";

const refresh = document.querySelector("#refreshBtn");

async function loadStudents() {
    setText("studentCount", "—");
    setText("studentCountStatus", "");
    const students = await getStudents();
    setText("studentCount", students.length);
    return true;
}

async function loadDeadline() {
    for (const id of ["deadline", "daysRemaining", "periodName"]) setText(id, "—");
    setText("periodStatus", "");
    const period = await currentPeriod();
    if (!period) {
        setText("periodStatus", "No clearance period has started.");
        return null;
    }
    setText("periodName", period.name);
    setText("deadline", formatDate(period.deadline));
    setText("daysRemaining", formatDaysRemaining(period.days_remaining));
    setText("periodStatus", period.is_open ? "Clearance period is open." : "Clearance deadline has passed.");
    return period;
}

async function load() {
    refresh.disabled = true;
    message("");
    try {
        const [studentsLoaded, period] = await Promise.all([
            loadSection(["student-count-section"], loadStudents, text => setText("studentCountStatus", text)),
            loadSection(["period-context", "deadline-section"], loadDeadline, text => setText("periodStatus", text))
        ]);
        if (studentsLoaded && period) message("Dashboard is up to date.");
    } finally {
        if (isPageVisible()) refresh.disabled = false;
    }
}

startPage(async () => {
    refresh.addEventListener("click", load);
    await load();
});

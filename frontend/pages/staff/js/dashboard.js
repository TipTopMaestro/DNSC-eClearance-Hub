import { getStudents } from "../../../services/staff.js";
import { formatDate, formatDaysRemaining } from "../../../utils/format.js";
import { startPage, setText, message, currentPeriod, handleError, isPageVisible } from "./staff-page.js";

const refresh = document.querySelector("#refreshBtn");

async function load() {
    refresh.disabled = true;
    message("Loading dashboard...");
    for (const id of ["studentCount", "deadline", "daysRemaining", "periodName"]) setText(id, "—");
    setText("periodStatus", "");

    try {
        const students = await getStudents();
        setText("studentCount", students.length);
        const period = await currentPeriod();
        if (!period) {
            message("No clearance period has started.");
            return;
        }
        setText("periodName", period.name);
        setText("deadline", formatDate(period.deadline));
        setText("daysRemaining", formatDaysRemaining(period.days_remaining));
        setText("periodStatus", period.is_open ? "Clearance period is open." : "Clearance deadline has passed.");
        message("Dashboard is up to date.");
    } catch (error) {
        handleError(error);
    } finally {
        if (isPageVisible()) refresh.disabled = false;
    }
}

startPage(async () => {
    refresh.addEventListener("click", load);
    await load();
});

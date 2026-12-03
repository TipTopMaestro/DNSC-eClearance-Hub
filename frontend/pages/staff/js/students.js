import { getStudents } from "../../../services/staff.js";
import { startPage, setText, message, handleError, isPageVisible } from "./staff-page.js";

const search = document.querySelector("#search");
const refresh = document.querySelector("#refreshBtn");
const rows = document.querySelector("#studentRows");
let students = [];

function render() {
    const query = search.value.trim().toLowerCase();
    const matches = students.filter(student =>
        [student.student_id, student.full_name, student.program, student.year_level]
            .some(value => String(value ?? "").toLowerCase().includes(query))
    );

    rows.replaceChildren();
    for (const student of matches) {
        const row = document.createElement("tr");
        for (const value of [student.student_id, student.full_name, student.program, student.year_level]) {
            const cell = document.createElement("td");
            cell.textContent = value ?? "—";
            row.append(cell);
        }
        const action = document.createElement("td");
        const link = document.createElement("a");
        link.className = "btn btn-outline";
        link.href = "./clearance.html?" + new URLSearchParams({ student_id: student.student_id });
        link.textContent = "Manage";
        link.setAttribute("aria-label", "Manage clearance for " + student.full_name);
        action.append(link);
        row.append(action);
        rows.append(row);
    }
    setText("resultCount", matches.length + " of " + students.length + " students");
}

async function load() {
    refresh.disabled = true;
    search.disabled = true;
    students = [];
    rows.replaceChildren();
    setText("resultCount", "");
    message("Loading students...");
    try {
        students = await getStudents();
        render();
        search.disabled = false;
        message(students.length ? "Student masterlist loaded." : "No students found.");
    } catch (error) {
        handleError(error);
    } finally {
        if (isPageVisible()) refresh.disabled = false;
    }
}

startPage(async () => {
    search.addEventListener("input", render);
    refresh.addEventListener("click", load);
    await load();
});

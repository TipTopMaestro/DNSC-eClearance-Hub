import { getStudents } from "../../../services/staff.js";
import { startPage, setText, message, handleError, isPageVisible } from "./staff-page.js";
import { renderTableState } from "../../../components/ui/table.js";

const search = document.querySelector("#search");
const refresh = document.querySelector("#refreshBtn");
const rows = document.querySelector("#studentRows");
let students = [];
const studentFields = ["student_id", "full_name", "program", "year_level", "action"];

function render() {
    const query = search.value.trim().toLowerCase();
    const matches = students.filter(student =>
        [student.student_id, student.full_name, student.program, student.year_level]
            .some(value => String(value ?? "").toLowerCase().includes(query))
    );

    rows.closest(".table-scroll").setAttribute("aria-busy", "false");
    rows.replaceChildren();

    if (!matches.length) {
        renderTableState(
            "studentRows",
            query ? "No students match your search." : "No student records are available.",
            studentFields
        );
    }

    for (const student of matches) {
        const row = document.createElement("tr");
        for (const value of [student.student_id, student.full_name, student.program, student.year_level]) {
            const cell = document.createElement("td");
            cell.textContent = value ?? "—";
            row.append(cell);
        }
        const action = document.createElement("td");
        const link = document.createElement("a");
        action.className = "table-action-cell";
        link.className = "btn btn-outline table-action";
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
    renderTableState("studentRows", "Loading student records…", studentFields, "loading");
    setText("resultCount", "");
    message("Loading students...");
    try {
        students = await getStudents();
        render();
        search.disabled = false;
        message(students.length ? "Student masterlist loaded." : "No students found.");
    } catch (error) {
        renderTableState(
            "studentRows",
            "Student records could not be loaded. Use Refresh to try again.",
            studentFields,
            "error"
        );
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

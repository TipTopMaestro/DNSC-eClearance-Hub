import { createClearancePeriod } from "../../../services/admin.js";
import { startPage, currentPeriod, setText, message, handleError, isPageVisible } from "./admin-page.js";

const refresh = document.querySelector("#refreshBtn");
const form = document.querySelector("#periodForm");
const name = document.querySelector("#name");
const startDate = document.querySelector("#startDate");
const days = document.querySelector("#workingDays");
const create = document.querySelector("#createBtn");
const result = document.querySelector("#createdResult");

function controls(busy) {
    const disabled = busy || !isPageVisible();
    for (const element of [refresh, name, startDate, days, create]) element.disabled = disabled;
}

async function renderCurrent() {
    for (const id of ["periodName", "currentId", "currentStart", "currentDeadline"]) setText(id, "—");
    setText("periodStatus", "");
    const period = await currentPeriod();
    if (!period) {
        setText("periodStatus", "No clearance period has started.");
        return;
    }
    setText("periodName", period.name);
    setText("currentId", period.period_id);
    setText("currentStart", period.start_date);
    setText("currentDeadline", period.deadline);
    setText("periodStatus", period.is_open ? "Clearance period is open." : "Clearance deadline has passed.");
}

async function load() {
    controls(true);
    message("Loading current period...");
    try {
        await renderCurrent();
        message("Current period information loaded.");
    } catch (error) {
        handleError(error);
    } finally {
        controls(false);
    }
}

startPage(async () => {
    refresh.addEventListener("click", load);
    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (create.disabled) return;
        const body = { name: name.value.trim(), start_date: startDate.value, working_days: Number(days.value) };
        if (!body.name || body.name.length > 100 || !body.start_date ||
            body.start_date < "2000-01-01" || body.start_date > "2098-12-31" ||
            !Number.isInteger(body.working_days) || body.working_days < 1 || body.working_days > 365) {
            message("Enter a valid name, date and 1–365 working days.");
            return;
        }
        if (!window.confirm("Create this clearance period?")) return;
        controls(true);
        result.hidden = true;
        message("Creating period and calculating deadline...");
        try {
            const created = await createClearancePeriod(body);
            setText("createdId", created.period_id);
            setText("createdName", created.name);
            setText("createdStart", created.start_date);
            setText("createdDays", created.working_days);
            setText("createdDeadline", created.deadline);
            result.hidden = false;
            form.reset();
            message("Clearance period created.");
            try {
                await renderCurrent();
            } catch (error) {
                handleError(error);
                if (isPageVisible()) message("Period created, but current period could not be refreshed.");
            }
        } catch (error) {
            handleError(error);
            if (error.status === 0 && isPageVisible()) {
                document.querySelector("#adminMessage").textContent += " Check the server before retrying; the period may already exist.";
            }
        } finally {
            controls(false);
        }
    });
    await load();
});

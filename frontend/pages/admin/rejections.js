import { getRejectionLogs } from "../../services/admin.js";
import { startPage, message } from "./admin-page.js";
import { createHistoryPager } from "./history.js";

startPage(async () => {
    const pager = createHistoryPager({
        fetchRows: getRejectionLogs,
        fields: ["rejection_id","batch_id","office","record_number","student_id_masked","reason","@rejected_at"],
        message
    });
    await pager.reset();
});

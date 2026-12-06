import { getRejectionLogs } from "../../../services/admin.js";
import { handleError, startPage, message } from "./admin-page.js";
import { createHistoryPager } from "../../../components/ui/pagination.js";

startPage(async () => {
    const pager = createHistoryPager({
        handleError,
        fetchRows: getRejectionLogs,
        fields: ["rejection_id","batch_id","office","record_number","student_id_masked","reason","@rejected_at"],
        message
    });
    await pager.reset();
});

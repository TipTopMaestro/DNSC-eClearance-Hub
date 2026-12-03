
import {
    getAuditLogs
} from "../../../services/admin.js";

import {
    handleError,
    startPage,
    message
} from "./admin-page.js";

import {
    createHistoryPager
} from "../../../components/ui/pagination.js";


startPage(async () => {
    const pager = createHistoryPager({
        handleError,
        fetchRows: getAuditLogs,

        fields: [
            "audit_id",
            "source",
            "username",
            "actor_user_id",
            "student_id",
            "period_id",
            "office",
            "action",
            "old_status",
            "new_status",
            "reason",
            "batch_id",
            "@created_at"
        ],

        message
    });

    await pager.reset();
});

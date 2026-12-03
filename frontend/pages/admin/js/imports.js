
import {
    getImportHistory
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

        fetchRows: getImportHistory,

        fields: [
            "batch_id",
            "office",
            "period_id",
            "filename",
            "source",
            "username",
            "@source_created_at",
            "@processed_at",
            "accepted_count",
            "rejected_count"
        ],

        message
    });

    await pager.reset();
});

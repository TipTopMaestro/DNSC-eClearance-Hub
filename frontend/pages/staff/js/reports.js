import { initializeReportDownload } from "../../../features/reports/report-download.js";
import { startPage, message, handleError, isPageVisible } from "./staff-page.js";

initializeReportDownload({
    startPage, message, handleError, isPageVisible,
    access: { registrarOnly: true }
});

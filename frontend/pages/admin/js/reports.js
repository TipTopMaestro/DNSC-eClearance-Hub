import { initializeReportDownload } from "../../../features/reports/report-download.js";
import { startPage, message, handleError, isPageVisible } from "./admin-page.js";

initializeReportDownload({ startPage, message, handleError, isPageVisible });

import { initializeVerification } from "../../../features/verification/verify-slip.js";
import { startPage, message, handleError, isPageVisible } from "./admin-page.js";

initializeVerification({ startPage, message, handleError, isPageVisible });

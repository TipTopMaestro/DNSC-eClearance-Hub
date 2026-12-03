const STATUS_CLASSES = {
    CLEARED: "status status-cleared",
    HOLD: "status status-hold",
    VALID: "status status-cleared",
    INVALID: "status status-error"
};

export function setStatus(element, status) {
    element.className = Object.prototype.hasOwnProperty.call(STATUS_CLASSES, status)
        ? STATUS_CLASSES[status]
        : "status status-neutral";
    element.textContent = status ?? "?";
}

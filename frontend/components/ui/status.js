export function setStatus(element, status) {
    const colors = {
        CLEARED: "cleared",
        HOLD: "hold",
        VALID: "cleared",
        INVALID: "error"
    };
    const color = Object.hasOwn(colors, status) ? colors[status] : "neutral";
    element.className = "status status-" + color;
    element.textContent = status ?? "?";
}

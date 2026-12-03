export function setProgress(bar, fill, percentage) {
    fill.style.width = percentage + "%";
    bar.setAttribute("aria-valuenow", String(percentage));
}

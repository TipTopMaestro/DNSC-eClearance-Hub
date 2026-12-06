export function setText(id, value) {
    document.getElementById(id).textContent = value ?? "—";
}

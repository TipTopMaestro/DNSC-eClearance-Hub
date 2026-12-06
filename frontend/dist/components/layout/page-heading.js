export function createAccountHeading(role) {
    // Static markup preserves the account fields and existing heading styles.
    const template = document.createElement("template");
    template.innerHTML = `
        <p class="muted">Account: <span id="username"></span> | Role: <span id="role"></span></p>
        <p id="officeInfo" hidden></p>
    `;
    const officeInfo = template.content.querySelector("#officeInfo");
    const office = document.createElement(role === "STAFF" ? "strong" : "span");
    office.id = "office";
    officeInfo.append(role === "STAFF" ? "Assigned office: " : "Office: ", office);
    return template.content;
}

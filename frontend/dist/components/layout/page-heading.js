export function createAccountHeading(role) {
    // Static markup preserves the account fields and existing heading styles.
    const template = document.createElement("template");
    template.innerHTML = `
        <p class="page-account">
            <span id="username"></span>
            <span aria-hidden="true">·</span>
            <span id="role"></span>
            <span id="officeInfo" hidden></span>
        </p>
    `;
    const officeInfo = template.content.querySelector("#officeInfo");
    const office = document.createElement(role === "STAFF" ? "strong" : "span");
    office.id = "office";
    officeInfo.append(role === "STAFF" ? "Assigned office: " : "Office: ", office);
    return template.content;
}

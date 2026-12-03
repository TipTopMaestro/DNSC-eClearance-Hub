export const ROLE_NAVIGATION = {
    STUDENT: [
        { label: "Dashboard", path: "./dashboard.html" },
        { label: "My Clearance & Deadline", path: "./clearance.html" },
        { label: "Clearance Slip", path: "./slip.html" }
    ],
    STAFF: [
        { label: "Dashboard", path: "./dashboard.html" },
        { label: "Students", path: "./students.html" },
        { label: "Manage Clearance", path: "./clearance.html" },
        {
            label: "Import Records",
            path: "./imports.html",
            restriction: "data-import-only"
        },
        { label: "Verify Slip", path: "./verify.html" },
        {
            label: "Reports",
            path: "./reports.html",
            restriction: "data-registrar-only"
        }
    ],
    ADMIN: [
        { label: "Dashboard", path: "./dashboard.html" },
        { label: "Registrar Sync", path: "./registrar.html" },
        { label: "Clearance Periods", path: "./periods.html" },
        { label: "Import History", path: "./imports.html" },
        { label: "Rejection Logs", path: "./rejections.html" },
        { label: "Audit Logs", path: "./audit.html" },
        { label: "Reports", path: "./reports.html" },
        { label: "Verify Slip", path: "./verify.html" }
    ]
};

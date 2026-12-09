export const ROLE_NAVIGATION = {
    STUDENT: [
        { label: "Dashboard", path: "./dashboard.html", icon: "dashboard", mobileLabel: "Home" },
        { label: "My Clearance & Deadline", path: "./clearance.html", icon: "calendar", mobileLabel: "Clearance" },
        { label: "Clearance Slip", path: "./slip.html", icon: "file-check", mobileLabel: "Slip" }
    ],
    STAFF: [
        { label: "Dashboard", path: "./dashboard.html", icon: "dashboard", mobileLabel: "Home" },
        { label: "Students", path: "./students.html", icon: "students" },
        {
            label: "Import Records",
            path: "./imports.html",
            icon: "upload",
            mobileLabel: "Import",
            restriction: "data-import-only"
        },
        { label: "Verify Slip", path: "./verify.html", icon: "scan", mobileLabel: "Verify" },
        {
            label: "Reports",
            path: "./reports.html",
            icon: "chart",
            restriction: "data-registrar-only"
        }
    ],
    ADMIN: [
        { label: "Dashboard", path: "./dashboard.html", icon: "dashboard" },
        { label: "Registrar Sync", path: "./registrar.html", icon: "refresh" },
        { label: "Clearance Periods", path: "./periods.html", icon: "calendar" },
        { label: "Import History", path: "./imports.html", icon: "file-check" },
        { label: "Rejection Logs", path: "./rejections.html", icon: "file-warning" },
        { label: "Audit Logs", path: "./audit.html", icon: "history" },
        { label: "Reports", path: "./reports.html", icon: "chart" },
        { label: "Verify Slip", path: "./verify.html", icon: "scan" }
    ]
};

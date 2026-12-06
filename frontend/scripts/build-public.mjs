import { cpSync, mkdirSync, rmSync } from "node:fs";

rmSync("dist", {
    recursive: true,
    force: true
});

mkdirSync("dist");

const files = [
    "index.html",
    "login.html",
    "forbidden.html",
    "offline.html",
    "manifest.json",
    "sw.js",
    "assets",
    "components",
    "core",
    "config",
    "features",
    "services",
    "utils",
    "pages"
];

for (const file of files) {
    cpSync(file, `dist/${file}`, {
        recursive: true
    });
}
// Native fragment links keep navigation functional without a router.
const links = [...document.querySelectorAll(".sidebar-nav a[href^='#']")];

function updateActiveLink() {
    const current = window.location.hash || links[0]?.hash;
    for (const link of links) {
        if (link.hash === current) {
            link.setAttribute("aria-current", "location");
        } else {
            link.removeAttribute("aria-current");
        }
    }
}

window.addEventListener("hashchange", updateActiveLink);
updateActiveLink();

const btn = document.querySelector(".menu-btn");
const nav = document.querySelector(".nav");
const links = document.querySelectorAll(".nav-link");
const img = document.querySelector(".screen-img");
const empty = document.querySelector(".screen-empty");
const items = document.querySelectorAll(
    ".hero-text, .hero-side, .meta, .preview, .section, .download-wrap, .foot-top"
);

const animationOptions = {
    threshold: 0.12
};

function closeMenu() {
    if (!btn || !nav) return;
    btn.setAttribute("aria-expanded", "false");
    btn.setAttribute("aria-label", "메뉴 열기");
    nav.classList.remove("is-open");
}

function toggleMenu() {
    if (!btn || !nav) return;
    const opened = btn.getAttribute("aria-expanded") === "true";
    btn.setAttribute("aria-expanded", String(!opened));
    btn.setAttribute("aria-label", opened ? "메뉴 열기" : "메뉴 닫기");
    nav.classList.toggle("is-open", !opened);
}

function checkImg() {
    if (!img || !empty) return;
    const loaded = img.complete && img.naturalWidth > 0;
    img.style.display = loaded ? "block" : "none";
    empty.style.display = loaded ? "none" : "grid";
}

function setAnimation() {
    items.forEach(item => {
        item.classList.add("reveal");
    });

    if (!("IntersectionObserver" in window)) {
        items.forEach(item => {
            item.classList.add("show");
        });

        return;
    }

    const observer = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (!entry.isIntersecting) return;
            entry.target.classList.add("show");
            observer.unobserve(entry.target);
        });
    }, animationOptions);

    items.forEach(item => {
        observer.observe(item);
    });
}

function setMenu() {
    if (!btn || !nav) return;
    btn.addEventListener("click", toggleMenu);
    links.forEach(link => {
        link.addEventListener("click", closeMenu);
    });

    document.addEventListener("click", event => {
        if (!nav.contains(event.target) && !btn.contains(event.target)) {
            closeMenu();
        }
    });

    document.addEventListener("keydown", event => {
        if (event.key === "Escape") {
            closeMenu();
        }
    });
}

function setImage() {
    if (!img || !empty) return;
    img.addEventListener("load", checkImg);
    img.addEventListener("error", checkImg);

    checkImg();
}

function init() {
    setMenu();
    setImage();
    setAnimation();
}
init();
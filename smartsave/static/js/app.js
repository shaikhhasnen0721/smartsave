// SmartSave Frontend Utilities, PWA Registration & Multi-Device Interactions

function formatINR(value) {
    const num = Number(value) || 0;
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    }).format(num);
}

// Register PWA Service Worker for mobile & desktop installability
if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
        navigator.serviceWorker.register("/sw.js").catch(() => {});
    });
}

document.addEventListener("DOMContentLoaded", function () {
    // 1. Desktop / Tablet Sidebar Collapse Toggle
    const sidebarToggle = document.getElementById("sidebarToggle");
    if (sidebarToggle) {
        if (localStorage.getItem("ss_sidebar_collapsed") === "true") {
            document.body.classList.add("sidebar-collapsed");
        }
        sidebarToggle.addEventListener("click", function () {
            document.body.classList.toggle("sidebar-collapsed");
            localStorage.setItem(
                "ss_sidebar_collapsed",
                document.body.classList.contains("sidebar-collapsed")
            );
        });
    }

    // 2. Dark Mode Toggle (syncs with localStorage & backend preference)
    const themeToggleBtn = document.getElementById("themeToggleBtn");
    const themeIcon = document.getElementById("themeIcon");
    const csrfMeta = document.querySelector('meta[name="csrf-token"]');

    function applyTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        localStorage.setItem("ss_theme", theme);
        if (themeIcon) {
            themeIcon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
        }
    }

    const currentTheme = document.documentElement.getAttribute("data-theme") || "light";
    applyTheme(currentTheme);

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener("click", function () {
            const nextTheme =
                document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
            applyTheme(nextTheme);

            const toggleUrl = themeToggleBtn.dataset.toggleUrl;
            if (toggleUrl && csrfMeta) {
                fetch(toggleUrl, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrfMeta.getAttribute("content"),
                    },
                    body: JSON.stringify({ dark_mode: nextTheme === "dark" }),
                }).catch(() => {});
            }
        });
    }

    // 3. PWA Install App Prompt (Android / Chrome / Edge)
    let deferredInstallPrompt = null;
    const installBtn = document.getElementById("pwaInstallBtn");
    window.addEventListener("beforeinstallprompt", function (e) {
        e.preventDefault();
        deferredInstallPrompt = e;
        if (installBtn) {
            installBtn.classList.remove("d-none");
        }
    });
    if (installBtn) {
        installBtn.addEventListener("click", async function () {
            if (!deferredInstallPrompt) return;
            deferredInstallPrompt.prompt();
            await deferredInstallPrompt.userChoice;
            deferredInstallPrompt = null;
            installBtn.classList.add("d-none");
        });
    }

    // 4. Receipt Preview Modal
    const receiptModal = document.getElementById("receiptPreviewModal");
    if (receiptModal) {
        receiptModal.addEventListener("show.bs.modal", function (event) {
            const button = event.relatedTarget;
            if (!button) return;
            const imgUrl = button.getAttribute("data-receipt-url");
            const title = button.getAttribute("data-receipt-title") || "Expense Receipt";
            const imgEl = document.getElementById("receiptModalImg");
            const titleEl = document.getElementById("receiptModalTitle");
            if (imgEl) imgEl.src = imgUrl;
            if (titleEl) titleEl.textContent = title;
        });
    }

    // 5. Custom Date Range Toggle on Dashboard / Reports
    const rangeSelect = document.getElementById("rangePresetSelect");
    const customRangeFields = document.getElementById("customDateRangeFields");
    if (rangeSelect && customRangeFields) {
        rangeSelect.addEventListener("change", function () {
            if (this.value === "custom") {
                customRangeFields.classList.remove("d-none");
            } else {
                customRangeFields.classList.add("d-none");
                this.form.submit();
            }
        });
    }
});

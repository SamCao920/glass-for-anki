/* Silica Glass for Anki — DOM & card-surface helpers */
(function () {
    "use strict";

    let observerStarted = false;

    function isDefaultOpaqueBg(bg) {
        if (!bg) return true;
        const normalized = bg.replace(/\s+/g, "").toLowerCase();
        return (
            normalized === "transparent" ||
            normalized === "rgba(0,0,0,0)" ||
            normalized === "rgb(255,255,255)" ||
            normalized === "rgb(245,245,245)" ||
            normalized === "rgb(44,44,44)" ||
            normalized === "rgb(54,54,54)"
        );
    }

    function adaptReviewerCardSurface() {
        if (!document.body || !document.body.classList.contains("silica-reviewer")) {
            return;
        }
        const cards = document.querySelectorAll("#qa .card, .card");
        cards.forEach((card) => {
            if (card.dataset.silicaAdapted === "1") return;
            const bg = window.getComputedStyle(card).backgroundColor;
            if (isDefaultOpaqueBg(bg)) {
                card.style.setProperty("background-color", "transparent", "important");
                card.style.setProperty("background-image", "none", "important");
            }
            card.dataset.silicaAdapted = "1";
        });
    }

    function startObserver() {
        if (observerStarted || !document.body) return;
        observerStarted = true;
        const observer = new MutationObserver(() => adaptReviewerCardSurface());
        observer.observe(document.body, { childList: true, subtree: true });
    }

    function setGlassStylesheetsEnabled(enabled) {
        for (const sheet of document.styleSheets) {
            if (sheet.href && sheet.href.includes("/web/glass.css")) {
                sheet.disabled = !enabled;
            }
        }
    }

    window.__silicaGlassSync = function (opts) {
        const root = document.documentElement;
        const body = document.body;
        if (!root || !body || !opts) return;

        const enabled = opts.enabled !== false;
        setGlassStylesheetsEnabled(enabled);

        if (!enabled) {
            root.classList.remove("silica-css-card");
            body.classList.remove("silica-unified-titlebar", "silica-pills");
            body.querySelectorAll(".hitem").forEach((el) => {
                el.classList.remove("silica-active-tab");
            });
            return;
        }

        root.classList.toggle("silica-css-card", !opts.usesNativeCard);
        body.classList.toggle("silica-unified-titlebar", !!opts.unifiedTitlebar);
        body.classList.toggle("silica-pills", !!opts.floatingPills);

        if (opts.isToolbar || body.classList.contains("silica-toolbar")) {
            body.querySelectorAll(".hitem").forEach((el) => {
                el.classList.toggle("silica-active-tab", !!opts.activeTabId && el.id === opts.activeTabId);
            });
        }

        adaptReviewerCardSurface();
        startObserver();
    };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", () => {
            adaptReviewerCardSurface();
            startObserver();
        });
    } else {
        adaptReviewerCardSurface();
        startObserver();
    }
})();

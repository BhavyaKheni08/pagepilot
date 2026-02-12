/**
 * PagePilot — Embeddable Chat Widget Snippet
 * ============================================
 * Drop this script into ANY website to add a floating
 * chat bubble that opens the PagePilot chat in an iFrame.
 *
 * Usage (add to the host site's <body>):
 *   <script src="https://your-app-domain.com/pagepilot.js"></script>
 *
 * Configuration (optional data attributes on the script tag):
 *   data-pagepilot-url   — override the chat URL
 *   data-pagepilot-color — brand color for the bubble (hex)
 *   data-pagepilot-pos   — "left" or "right" (default: right)
 */
(function () {
    "use strict";

    /* ── Config ─────────────────────────────────────────────── */
    const scriptEl = document.currentScript;
    const CHAT_URL =
        (scriptEl && scriptEl.getAttribute("data-pagepilot-url")) ||
        window.location.origin + "/widget/chat";
    const BRAND_COLOR =
        (scriptEl && scriptEl.getAttribute("data-pagepilot-color")) || "#6366f1";
    const POSITION =
        (scriptEl && scriptEl.getAttribute("data-pagepilot-pos")) || "right";

    const BUBBLE_SIZE = 60;
    const IFRAME_WIDTH = 400;
    const IFRAME_HEIGHT = 620;
    const OFFSET = 20;

    let isOpen = false;
    let iframe = null;
    let bubble = null;
    let overlay = null;

    /* ── Helpers ────────────────────────────────────────────── */
    function css(el, styles) {
        Object.assign(el.style, styles);
    }

    /* ── Create the floating bubble ─────────────────────────── */
    function createBubble() {
        bubble = document.createElement("div");
        bubble.id = "pagepilot-bubble";
        bubble.setAttribute("role", "button");
        bubble.setAttribute("aria-label", "Open PagePilot Chat");
        bubble.setAttribute("tabindex", "0");

        css(bubble, {
            position: "fixed",
            bottom: OFFSET + "px",
            [POSITION]: OFFSET + "px",
            width: BUBBLE_SIZE + "px",
            height: BUBBLE_SIZE + "px",
            borderRadius: "50%",
            background: "linear-gradient(135deg, " + BRAND_COLOR + ", #8b5cf6)",
            boxShadow:
                "0 4px 14px rgba(99, 102, 241, 0.4), 0 0 0 0 rgba(99, 102, 241, 0.3)",
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: "2147483646",
            transition: "transform 0.3s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.3s ease",
            animation: "pagepilot-pulse 2.5s ease-in-out infinite",
        });

        // Icon (compass SVG)
        bubble.innerHTML =
            '<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>';

        bubble.addEventListener("click", toggle);
        bubble.addEventListener("keydown", function (e) {
            if (e.key === "Enter" || e.key === " ") toggle();
        });
        bubble.addEventListener("mouseenter", function () {
            css(bubble, { transform: "scale(1.1)" });
        });
        bubble.addEventListener("mouseleave", function () {
            css(bubble, { transform: isOpen ? "scale(1) rotate(45deg)" : "scale(1)" });
        });

        document.body.appendChild(bubble);
    }

    /* ── Create the iframe container ────────────────────────── */
    function createIframe() {
        iframe = document.createElement("iframe");
        iframe.id = "pagepilot-iframe";
        iframe.src = CHAT_URL;
        iframe.setAttribute("title", "PagePilot Chat");
        iframe.setAttribute("allow", "clipboard-write");

        css(iframe, {
            position: "fixed",
            bottom: OFFSET + BUBBLE_SIZE + 12 + "px",
            [POSITION]: OFFSET + "px",
            width: IFRAME_WIDTH + "px",
            height: IFRAME_HEIGHT + "px",
            maxHeight: "calc(100vh - " + (OFFSET * 2 + BUBBLE_SIZE + 16) + "px)",
            maxWidth: "calc(100vw - " + OFFSET * 2 + "px)",
            border: "none",
            borderRadius: "16px",
            boxShadow:
                "0 24px 80px rgba(0,0,0,0.25), 0 0 0 1px rgba(255,255,255,0.05)",
            zIndex: "2147483647",
            opacity: "0",
            transform: "translateY(16px) scale(0.95)",
            transition:
                "opacity 0.3s cubic-bezier(0.16, 1, 0.3, 1), transform 0.3s cubic-bezier(0.16, 1, 0.3, 1)",
            pointerEvents: "none",
            colorScheme: "normal",
        });

        document.body.appendChild(iframe);
    }

    /* ── Toggle open/close ──────────────────────────────────── */
    function toggle() {
        isOpen = !isOpen;

        if (isOpen) {
            css(iframe, {
                opacity: "1",
                transform: "translateY(0) scale(1)",
                pointerEvents: "auto",
            });
            css(bubble, { transform: "rotate(45deg)" });
            // Replace icon with X
            bubble.innerHTML =
                '<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
        } else {
            css(iframe, {
                opacity: "0",
                transform: "translateY(16px) scale(0.95)",
                pointerEvents: "none",
            });
            css(bubble, { transform: "rotate(0deg)" });
            bubble.innerHTML =
                '<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>';
        }
    }

    /* ── Inject pulse animation ─────────────────────────────── */
    function injectStyles() {
        var style = document.createElement("style");
        style.textContent =
            "@keyframes pagepilot-pulse{0%,100%{box-shadow:0 4px 14px rgba(99,102,241,0.4),0 0 0 0 rgba(99,102,241,0.3)}50%{box-shadow:0 4px 14px rgba(99,102,241,0.4),0 0 0 8px rgba(99,102,241,0)}}";
        document.head.appendChild(style);
    }

    /* ── Init ────────────────────────────────────────────────── */
    function init() {
        if (document.getElementById("pagepilot-bubble")) return; // already loaded
        injectStyles();
        createBubble();
        createIframe();
    }

    // Run when DOM is ready
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();

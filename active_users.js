/*
 * active_users.js
 * Sends a heartbeat to the Flask server every few seconds and shows
 * how many people currently have the site open.
 */
(function () {
    var HEARTBEAT_MS = 10000;          // ping every 10 seconds
    var STORAGE_KEY = "netflix_visitor_id";

    var badge = document.getElementById("activeUsers");
    if (!badge) return;

    var countEl = badge.querySelector(".au-count");
    var labelEl = badge.querySelector(".au-label");

    // One id per browser, so several tabs from the same person count once
    function makeId() {
        if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
        return "u" + Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
    }

    function getVisitorId() {
        try {
            var id = localStorage.getItem(STORAGE_KEY);
            if (!id) {
                id = makeId();
                localStorage.setItem(STORAGE_KEY, id);
            }
            return id;
        } catch (e) {
            return makeId();           // storage blocked: fall back to a per-page id
        }
    }

    var visitorId = getVisitorId();

    function render(n) {
        countEl.textContent = n;
        labelEl.textContent = n === 1 ? "online active user" : "online active users";
        badge.classList.remove("offline");
    }

    function heartbeat() {
        fetch("/api/heartbeat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id: visitorId })
        })
            .then(function (r) { return r.json(); })
            .then(function (data) { render(data.active); })
            .catch(function () { badge.classList.add("offline"); });
    }

    // tell the server straight away when the page is closed
    function leave() {
        if (navigator.sendBeacon) {
            navigator.sendBeacon(
                "/api/leave",
                new Blob([JSON.stringify({ id: visitorId })], { type: "application/json" })
            );
        }
    }

    heartbeat();
    setInterval(heartbeat, HEARTBEAT_MS);

    document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "visible") heartbeat();
    });

    window.addEventListener("pagehide", leave);
})();
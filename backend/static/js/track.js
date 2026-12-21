/* Lightweight public telemetry for duration & interaction events */
(function () {
  const startTime = Date.now();
  const path = window.location.pathname;
  if (path.startsWith("/web-admin") || path.startsWith("/admin")) return;

  function sendBeaconPayload(payload) {
    const body = JSON.stringify(payload);
    if (navigator.sendBeacon) {
      const blob = new Blob([body], { type: "application/json" });
      navigator.sendBeacon("/api/pages/track/", blob);
    } else {
      fetch("/api/pages/track/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: body,
        keepalive: true,
      }).catch(function () {});
    }
  }

  window.addEventListener("pagehide", function () {
    const duration_ms = Math.max(0, Date.now() - startTime);
    sendBeaconPayload({
      kind: "duration",
      path: path,
      title: document.title,
      duration_ms: duration_ms,
    });
  });

  document.addEventListener("click", function (e) {
    const target = e.target.closest("[data-track]");
    if (!target) return;
    sendBeaconPayload({
      kind: "event",
      name: target.getAttribute("data-track"),
      path: path,
      meta: { label: (target.textContent || "").trim().slice(0, 60) },
    });
  });

  if (path === "/search/") {
    const q = new URLSearchParams(window.location.search).get("q");
    if (q) {
      sendBeaconPayload({ kind: "event", name: "search", path: path, meta: { query: q } });
    }
  }
})();

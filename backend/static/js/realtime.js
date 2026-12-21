/* Real-time polling engine (with visibility pause, backoff, and optional Channels WS) */
const RealtimeEngine = (function () {
  let lastSince = null;
  let intervalMs = 5000;
  let timerId = null;
  let listeners = [];
  let prevUnreadMessages = null;

  function subscribe(fn) {
    listeners.push(fn);
  }

  function countUp(el, targetVal) {
    if (!el) return;
    const end = Number(targetVal);
    if (Number.isNaN(end)) {
      el.textContent = targetVal;
      return;
    }
    const start = Number(el.textContent) || 0;
    if (start === end) return;
    const steps = 12;
    let current = 0;
    const stepVal = (end - start) / steps;
    const id = setInterval(function () {
      current += 1;
      if (current >= steps) {
        el.textContent = String(end);
        clearInterval(id);
      } else {
        el.textContent = String(Math.round(start + stepVal * current));
      }
    }, 22);
  }

  async function poll() {
    if (document.hidden || typeof AuthHelper === "undefined" || !AuthHelper.isAuthenticated()) {
      scheduleNext();
      return;
    }

    try {
      const feed = await AdminApi.getLiveFeed(lastSince);
      lastSince = feed.server_time;
      intervalMs = 5000;

      const label = document.getElementById("live-updated-label");
      if (label) label.textContent = "Updated " + new Date().toLocaleTimeString();

      const badge = document.getElementById("sidebar-unread-badge");
      if (badge) {
        badge.textContent = String(feed.unread_messages || 0);
        badge.classList.toggle("hidden", !feed.unread_messages);
      }

      const bellBadge = document.getElementById("topbar-notif-badge");
      if (bellBadge) {
        bellBadge.textContent = String(feed.unread_notifications || 0);
        bellBadge.classList.toggle("hidden", !feed.unread_notifications);
      }

      if (prevUnreadMessages !== null && feed.unread_messages > prevUnreadMessages) {
        UIHelper.showToast("New contact message received.", "success");
      }
      prevUnreadMessages = feed.unread_messages;

      listeners.forEach(function (fn) {
        fn(feed);
      });
    } catch (_) {
      intervalMs = Math.min(30000, intervalMs * 2);
    }

    scheduleNext();
  }

  function scheduleNext() {
    clearTimeout(timerId);
    timerId = setTimeout(poll, intervalMs);
  }

  function start() {
    if (window.REALTIME_BACKEND === "channels" && "WebSocket" in window) {
      const proto = window.location.protocol === "https:" ? "wss://" : "ws://";
      try {
        const ws = new WebSocket(proto + window.location.host + "/ws/admin/live/");
        ws.onmessage = function (evt) {
          const data = JSON.parse(evt.data);
          listeners.forEach(function (fn) { fn(data); });
        };
        ws.onerror = function () { poll(); };
        return;
      } catch (_) {}
    }
    poll();
  }

  document.addEventListener("visibilitychange", function () {
    if (!document.hidden) poll();
  });

  return { start, subscribe, countUp };
})();

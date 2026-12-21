/* Global luxury Toast Notification System (window.toast) */
(function (global) {
  const MAX_VISIBLE = 4;
  const DEFAULTS = {
    success: 3000,
    info: 4000,
    warning: 5000,
    error: 7000,
    loading: 0,
  };

  const ICONS = {
    success: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>',
    error: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>',
    warning: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    info: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>',
    loading: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" class="toast-spin" aria-hidden="true"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>',
  };

  let visible = [];
  let queue = [];
  let recentMap = {};

  function getContainer() {
    let el = document.getElementById("toast-container");
    if (!el) {
      el = document.createElement("div");
      el.id = "toast-container";
      el.className = "toast-container";
      el.setAttribute("role", "region");
      el.setAttribute("aria-label", "Notifications");
      document.body.appendChild(el);
    }
    return el;
  }

  function pumpQueue() {
    while (visible.length < MAX_VISIBLE && queue.length > 0) {
      const next = queue.shift();
      mountToast(next);
    }
  }

  function mountToast(item) {
    const container = getContainer();
    visible.unshift(item);

    const card = document.createElement("div");
    card.className = "toast toast--" + item.type;
    card.setAttribute("role", item.type === "error" ? "alert" : "status");
    card.setAttribute("aria-live", item.type === "error" ? "assertive" : "polite");
    card.tabIndex = 0;

    item.el = card;
    renderCard(item);
    container.prepend(card);
    setupTimers(item);
    setupInteractions(item);
  }

  function renderCard(item) {
    const card = item.el;
    if (!card) return;
    card.className = "toast toast--" + item.type;
    card.innerHTML = "";

    const row = document.createElement("div");
    row.className = "toast__row";

    const icon = document.createElement("span");
    icon.className = "toast__icon toast__icon--" + item.type;
    icon.innerHTML = ICONS[item.type] || ICONS.info;

    const body = document.createElement("div");
    body.className = "toast__body";

    if (item.title) {
      const t = document.createElement("div");
      t.className = "toast__title";
      t.textContent = item.title;
      body.appendChild(t);
    }

    const msg = document.createElement("div");
    msg.className = "toast__msg";
    msg.textContent = item.message;
    body.appendChild(msg);

    if (item.count > 1) {
      const cnt = document.createElement("span");
      cnt.className = "toast__count";
      cnt.textContent = "x" + item.count;
      body.appendChild(cnt);
    }

    if (item.actionLabel && typeof item.onAction === "function") {
      const act = document.createElement("button");
      act.type = "button";
      act.className = "btn-text-link toast__action";
      act.textContent = item.actionLabel;
      act.addEventListener("click", function (e) {
        e.stopPropagation();
        item.onAction();
        dismiss(item);
      });
      body.appendChild(act);
    }

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "toast__close";
    closeBtn.setAttribute("aria-label", "Dismiss notification");
    closeBtn.innerHTML = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M18 6L6 18M6 6l12 12"/></svg>';
    closeBtn.addEventListener("click", function (e) {
      e.stopPropagation();
      dismiss(item);
    });

    row.appendChild(icon);
    row.appendChild(body);
    row.appendChild(closeBtn);
    card.appendChild(row);

    if (item.duration > 0) {
      const bar = document.createElement("div");
      bar.className = "toast__progress";
      bar.style.transition = "none";
      bar.style.width = "100%";
      card.appendChild(bar);
      item.barEl = bar;
    } else {
      item.barEl = null;
    }
  }

  function setupTimers(item) {
    clearTimeout(item.timerId);
    if (!item.duration || item.duration <= 0) return;

    item.remaining = item.remaining != null ? item.remaining : item.duration;
    item.startedAt = Date.now();

    if (item.barEl) {
      requestAnimationFrame(function () {
        if (!item.barEl) return;
        item.barEl.style.transition = "width " + item.remaining + "ms linear";
        item.barEl.style.width = "0%";
      });
    }

    item.timerId = setTimeout(function () {
      dismiss(item);
    }, item.remaining);
  }

  function pauseItem(item) {
    if (!item.duration || item.duration <= 0 || item.paused) return;
    item.paused = true;
    clearTimeout(item.timerId);
    const elapsed = Date.now() - (item.startedAt || Date.now());
    item.remaining = Math.max(0, (item.remaining || item.duration) - elapsed);
    if (item.barEl) {
      const pct = Math.max(0, (item.remaining / item.duration) * 100);
      item.barEl.style.transition = "none";
      item.barEl.style.width = pct + "%";
    }
  }

  function resumeItem(item) {
    if (!item.duration || item.duration <= 0 || !item.paused) return;
    item.paused = false;
    setupTimers(item);
  }

  function setupInteractions(item) {
    const card = item.el;
    let touchStartX = 0;

    card.addEventListener("mouseenter", function () { pauseItem(item); });
    card.addEventListener("mouseleave", function () { resumeItem(item); });
    card.addEventListener("focusin", function () { pauseItem(item); });
    card.addEventListener("focusout", function () { resumeItem(item); });
    card.addEventListener("click", function () {
      if (item.type !== "loading") dismiss(item);
    });
    card.addEventListener("touchstart", function (e) {
      touchStartX = e.touches[0].clientX;
    }, { passive: true });
    card.addEventListener("touchend", function (e) {
      const dx = e.changedTouches[0].clientX - touchStartX;
      if (Math.abs(dx) > 60) dismiss(item);
    }, { passive: true });
  }

  function dismiss(item) {
    clearTimeout(item.timerId);
    visible = visible.filter(function (x) { return x !== item; });
    if (item.el) {
      item.el.classList.add("is-leaving");
      setTimeout(function () {
        if (item.el && item.el.parentNode) item.el.parentNode.removeChild(item.el);
        pumpQueue();
      }, 200);
    } else {
      pumpQueue();
    }
  }

  function show(type, message, opts) {
    opts = opts || {};
    const duration = opts.duration !== undefined ? opts.duration : DEFAULTS[type] || 4000;
    const dedupeKey = type + "::" + message;
    const now = Date.now();

    if (type !== "loading" && recentMap[dedupeKey] && now - recentMap[dedupeKey].ts < 1000) {
      const existing = recentMap[dedupeKey].item;
      if (visible.includes(existing)) {
        existing.count += 1;
        existing.remaining = duration;
        renderCard(existing);
        setupTimers(existing);
        return createHandle(existing);
      }
    }

    const item = {
      type: type,
      title: opts.title || "",
      message: String(message || ""),
      duration: duration,
      remaining: duration,
      actionLabel: opts.actionLabel || "",
      onAction: opts.onAction || null,
      count: 1,
      paused: false,
      timerId: null,
      el: null,
      barEl: null,
    };

    recentMap[dedupeKey] = { ts: now, item: item };

    if (visible.length >= MAX_VISIBLE) {
      queue.push(item);
    } else {
      mountToast(item);
    }

    return createHandle(item);
  }

  function createHandle(item) {
    return {
      update: function (nextOpts) {
        nextOpts = nextOpts || {};
        if (nextOpts.type) item.type = nextOpts.type;
        if (nextOpts.message !== undefined) item.message = String(nextOpts.message);
        if (nextOpts.title !== undefined) item.title = nextOpts.title;
        if (nextOpts.duration !== undefined) {
          item.duration = nextOpts.duration;
          item.remaining = nextOpts.duration;
        }
        renderCard(item);
        setupTimers(item);
      },
      success: function (msg, opts) {
        this.update(Object.assign({ type: "success", message: msg, duration: DEFAULTS.success }, opts || {}));
      },
      error: function (msg, opts) {
        this.update(Object.assign({ type: "error", message: msg, duration: DEFAULTS.error }, opts || {}));
      },
      close: function () {
        dismiss(item);
      },
    };
  }

  document.addEventListener("visibilitychange", function () {
    visible.forEach(function (item) {
      if (document.hidden) pauseItem(item);
      else resumeItem(item);
    });
  });

  document.addEventListener("DOMContentLoaded", function () {
    const msgScript = document.getElementById("django-messages-json");
    if (msgScript) {
      try {
        const list = JSON.parse(msgScript.textContent || "[]");
        list.forEach(function (m) {
          const lvl = (m.tags || "info").includes("error") ? "error"
            : (m.tags || "").includes("warning") ? "warning"
            : (m.tags || "").includes("success") ? "success" : "info";
          show(lvl, m.message);
        });
      } catch (_) {}
    }

    const flash = new URLSearchParams(window.location.search).get("toast");
    if (flash === "saved") show("success", "Changes saved.");
  });

  global.toast = {
    success: (msg, opts) => show("success", msg, opts),
    error: (msg, opts) => show("error", msg, opts),
    warning: (msg, opts) => show("warning", msg, opts),
    info: (msg, opts) => show("info", msg, opts),
    loading: (msg, opts) => show("loading", msg, opts),
  };
})(window);

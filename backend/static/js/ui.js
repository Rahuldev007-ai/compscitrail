/* Light UI helpers (menu, dialog, toast, announcement bar, scroll reveal) */
const UIHelper = (function () {
  function initAnnouncementBar() {
    const bar = document.getElementById("announcement-bar");
    const closeBtn = document.getElementById("announcement-close");
    if (!bar || !closeBtn) return;

    if (sessionStorage.getItem("compscitrail_bar_dismissed") === "1") {
      bar.classList.add("hidden");
    }

    closeBtn.addEventListener("click", function () {
      bar.classList.add("hidden");
      sessionStorage.setItem("compscitrail_bar_dismissed", "1");
    });
  }

  function initMobileMenu() {
    const openBtn = document.getElementById("mobile-menu-open");
    const closeBtn = document.getElementById("mobile-menu-close");
    const drawer = document.getElementById("mobile-drawer");
    if (!openBtn || !closeBtn || !drawer) return;

    function open() {
      drawer.classList.add("is-open");
      drawer.setAttribute("aria-hidden", "false");
      openBtn.setAttribute("aria-expanded", "true");
      closeBtn.focus();
    }

    function close() {
      drawer.classList.remove("is-open");
      drawer.setAttribute("aria-hidden", "true");
      openBtn.setAttribute("aria-expanded", "false");
      openBtn.focus();
    }

    openBtn.addEventListener("click", open);
    closeBtn.addEventListener("click", close);
    drawer.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", close);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && drawer.classList.contains("is-open")) {
        close();
      }
    });
  }

  function syncAuthVisibility() {
    const authed = typeof AuthHelper !== "undefined" && AuthHelper.isAuthenticated();
    document.querySelectorAll(".auth-only").forEach(function (el) {
      el.classList.toggle("hidden", !authed);
    });
    document.querySelectorAll(".guest-only").forEach(function (el) {
      el.classList.toggle("hidden", authed);
    });
  }

  function showToast(message, type, opts) {
    if (typeof window.toast !== "undefined") {
      const fn = window.toast[type] || window.toast.info;
      return fn(message, opts);
    }
    return null;
  }

  function initDialogs() {
    document.querySelectorAll("dialog.app-dialog").forEach(function (dlg) {
      dlg.addEventListener("click", function (e) {
        const rect = dlg.getBoundingClientRect();
        const inside =
          e.clientX >= rect.left &&
          e.clientX <= rect.right &&
          e.clientY >= rect.top &&
          e.clientY <= rect.bottom;
        if (!inside) dlg.close();
      });
    });
  }

  function initReveal() {
    const nodes = document.querySelectorAll(".reveal");
    if (!nodes.length || !("IntersectionObserver" in window)) {
      nodes.forEach(function (n) {
        n.classList.add("is-visible");
      });
      return;
    }

    const observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.1 }
    );

    nodes.forEach(function (n) {
      observer.observe(n);
    });
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  return {
    init: function () {
      initAnnouncementBar();
      initMobileMenu();
      syncAuthVisibility();
      initDialogs();
      initReveal();
    },
    showToast,
    escapeHtml,
  };
})();

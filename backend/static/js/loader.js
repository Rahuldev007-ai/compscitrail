/* Global button loader, full-page auth overlay, and 15s timeout fetch helper */
const LoaderHelper = (function () {
  function setLoading(btn, isLoading, loadingText) {
    if (!btn) return;
    const spinner = btn.querySelector(".btn-spinner");
    const labelEl = btn.querySelector(".btn-label");

    if (isLoading) {
      if (!btn.dataset.origWidth) {
        btn.dataset.origWidth = btn.offsetWidth ? btn.offsetWidth + "px" : "";
      }
      if (btn.dataset.origWidth) btn.style.minWidth = btn.dataset.origWidth;
      if (labelEl) {
        if (!btn.dataset.origText) btn.dataset.origText = labelEl.textContent;
        if (loadingText) labelEl.textContent = loadingText;
      } else {
        if (!btn.dataset.origText) btn.dataset.origText = btn.textContent;
        if (loadingText) btn.textContent = loadingText;
      }
      if (spinner) spinner.classList.remove("hidden");
      btn.disabled = true;
      btn.setAttribute("aria-busy", "true");
    } else {
      btn.disabled = false;
      btn.removeAttribute("aria-busy");
      if (spinner) spinner.classList.add("hidden");
      if (labelEl && btn.dataset.origText) {
        labelEl.textContent = btn.dataset.origText;
      } else if (btn.dataset.origText) {
        btn.textContent = btn.dataset.origText;
      }
    }
  }

  function showOverlay(text) {
    let overlay = document.getElementById("auth-loading-overlay");
    if (!overlay) {
      overlay = document.createElement("div");
      overlay.id = "auth-loading-overlay";
      overlay.className = "auth-overlay";
      overlay.setAttribute("role", "status");
      overlay.setAttribute("aria-live", "polite");
      overlay.innerHTML = `<div class="auth-overlay__box">
        <span class="btn-spinner" style="width:24px;height:24px;"></span>
        <p id="auth-overlay-text" style="margin:0.75rem 0 0;"></p>
      </div>`;
      document.body.appendChild(overlay);
    }
    const label = document.getElementById("auth-overlay-text");
    if (label) label.textContent = text || "Please wait...";
    overlay.classList.remove("hidden");
  }

  function hideOverlay() {
    const overlay = document.getElementById("auth-loading-overlay");
    if (overlay) overlay.classList.add("hidden");
  }

  async function fetchWithTimeout(url, options, timeoutMs) {
    const controller = new AbortController();
    const ms = timeoutMs || 15000;
    const timer = setTimeout(function () {
      controller.abort();
    }, ms);
    try {
      const resp = await fetch(url, Object.assign({}, options || {}, { signal: controller.signal }));
      const data = await resp.json().catch(function () { return {}; });
      return { ok: resp.ok, status: resp.status, headers: resp.headers, data: data };
    } finally {
      clearTimeout(timer);
    }
  }

  return { setLoading, showOverlay, hideOverlay, fetchWithTimeout };
})();

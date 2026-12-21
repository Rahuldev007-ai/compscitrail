const ApiHelper = (function () {
  function notifyHttpError(status, errData, retryAfter) {
    if (typeof window.toast === "undefined") return;
    if (status === 400) {
      const count = Object.keys(errData || {}).length;
      window.toast.warning(count ? `Please fix ${count} field${count > 1 ? "s" : ""}.` : "Please check your input.");
    } else if (status === 401) {
      window.toast.error("Your session expired.", {
        actionLabel: "Log in",
        onAction: function () {
          window.location.href = "/login/?next=" + encodeURIComponent(window.location.pathname);
        },
      });
    } else if (status === 403) {
      window.toast.error(errData.detail || "You do not have permission for this action.");
    } else if (status === 413) {
      window.toast.error("Image too large. Maximum size is 2 MB.");
    } else if (status === 429) {
      const sec = retryAfter || 60;
      window.toast.warning(`Too many attempts, try again in ${sec} seconds.`);
    } else if (status >= 500) {
      window.toast.error("Something went wrong on our server.");
    }
  }

  async function request(path, options = {}) {
    const isFormData = typeof FormData !== "undefined" && options.body instanceof FormData;
    const headers = Object.assign(
      isFormData ? {} : { "Content-Type": "application/json" },
      options.headers || {}
    );

    const token = AuthHelper.getAccessToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    let response = await fetch(path, Object.assign({}, options, { headers }));

    if (response.status === 401 && token) {
      const newAccess = await refreshAccessTokenSafe();
      if (newAccess) {
        headers.Authorization = `Bearer ${newAccess}`;
        response = await fetch(path, Object.assign({}, options, { headers }));
      }
    }

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      const retryAfter = response.headers.get("Retry-After");
      if (!options.silentToast) {
        notifyHttpError(response.status, err, retryAfter);
      }
      const error = new Error(err.detail || `Request failed (${response.status})`);
      error.data = err;
      error.status = response.status;
      throw error;
    }

    if (response.status === 204) return null;
    return response.json();
  }

  async function refreshAccessTokenSafe() {
    try {
      return await AuthHelper.refreshAccessToken();
    } catch (_) {
      return null;
    }
  }

  return {
    request,
    get: (path, opts) => request(path, opts),
    post: (path, body, opts) => request(path, Object.assign({ method: "POST", body: JSON.stringify(body) }, opts || {})),
    put: (path, body, opts) => request(path, Object.assign({ method: "PUT", body: JSON.stringify(body) }, opts || {})),
    patch: (path, body, opts) => request(path, Object.assign({ method: "PATCH", body: JSON.stringify(body) }, opts || {})),
    delete: (path, opts) => request(path, Object.assign({ method: "DELETE" }, opts || {})),
    upload: (path, formData, opts) => request(path, Object.assign({ method: "POST", body: formData }, opts || {})),
  };
})();

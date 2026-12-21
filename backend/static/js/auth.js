const AuthHelper = (function () {
  const ACCESS_KEY = "compscitrail_access_token";
  const REFRESH_KEY = "compscitrail_refresh_token";

  function getAccessToken() {
    return localStorage.getItem(ACCESS_KEY) || sessionStorage.getItem(ACCESS_KEY);
  }

  function getRefreshToken() {
    return localStorage.getItem(REFRESH_KEY) || sessionStorage.getItem(REFRESH_KEY);
  }

  function setTokens(tokens, rememberMe) {
    const store = rememberMe === false ? sessionStorage : localStorage;
    const other = rememberMe === false ? localStorage : sessionStorage;
    if (tokens && tokens.access) {
      store.setItem(ACCESS_KEY, tokens.access);
      other.removeItem(ACCESS_KEY);
    }
    if (tokens && tokens.refresh) {
      store.setItem(REFRESH_KEY, tokens.refresh);
      other.removeItem(REFRESH_KEY);
    }
  }

  function saveTokens(access, refresh, rememberMe) {
    setTokens({ access: access, refresh: refresh }, rememberMe);
  }

  function clearTokens() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    sessionStorage.removeItem(ACCESS_KEY);
    sessionStorage.removeItem(REFRESH_KEY);
  }

  function isAuthenticated() {
    return Boolean(getAccessToken());
  }

  function getSafeNext(fallback) {
    const nextParam = new URLSearchParams(window.location.search).get("next");
    if (nextParam && nextParam.startsWith("/") && !nextParam.startsWith("//")) {
      return nextParam;
    }
    return fallback || "/panel/";
  }

  function redirectAfterAuth(nextUrl) {
    window.location.href = nextUrl || getSafeNext("/panel/");
  }

  async function login(username, password, rememberMe) {
    const response = await fetch("/api/auth/token/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      const error = new Error(err.detail || "Invalid credentials");
      error.status = response.status;
      error.retryAfter = response.headers.get("Retry-After");
      throw error;
    }

    const data = await response.json();
    setTokens(data, rememberMe);
    return data;
  }

  async function refreshAccessToken() {
    const refresh = getRefreshToken();
    if (!refresh) return null;

    const response = await fetch("/api/auth/token/refresh/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
    });

    if (!response.ok) {
      clearTokens();
      return null;
    }

    const data = await response.json();
    const usingSession = Boolean(sessionStorage.getItem(REFRESH_KEY));
    setTokens({ access: data.access }, !usingSession);
    return data.access;
  }

  function logout() {
    clearTokens();
  }

  function logoutAndRedirect() {
    clearTokens();
    window.location.href = "/";
  }

  function syncHeaderAuthButtons() {
    const loginBtn = document.getElementById("nav-login-btn");
    const logoutBtn = document.getElementById("nav-logout-btn");
    if (loginBtn && logoutBtn) {
      if (isAuthenticated()) {
        loginBtn.classList.add("hidden");
        logoutBtn.classList.remove("hidden");
      } else {
        loginBtn.classList.remove("hidden");
        logoutBtn.classList.add("hidden");
      }
    }
  }

  return {
    getAccessToken,
    getRefreshToken,
    setTokens,
    saveTokens,
    clearTokens,
    isAuthenticated,
    getSafeNext,
    redirectAfterAuth,
    login,
    refreshAccessToken,
    logout,
    logoutAndRedirect,
    syncHeaderAuthButtons,
  };
})();

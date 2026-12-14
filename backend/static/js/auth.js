const AuthHelper = (function () {
  const ACCESS_KEY = "compscitrail_access_token";
  const REFRESH_KEY = "compscitrail_refresh_token";

  function getAccessToken() {
    return localStorage.getItem(ACCESS_KEY);
  }

  function getRefreshToken() {
    return localStorage.getItem(REFRESH_KEY);
  }

  function setTokens(tokens) {
    if (tokens && tokens.access) localStorage.setItem(ACCESS_KEY, tokens.access);
    if (tokens && tokens.refresh) localStorage.setItem(REFRESH_KEY, tokens.refresh);
  }

  function clearTokens() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  }

  function isAuthenticated() {
    return Boolean(getAccessToken());
  }

  async function login(username, password) {
    const response = await fetch("/api/auth/token/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || "Invalid credentials");
    }

    const data = await response.json();
    setTokens(data);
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
    setTokens({ access: data.access });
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
    if (!loginBtn || !logoutBtn) return;

    if (isAuthenticated()) {
      loginBtn.classList.add("hidden");
      logoutBtn.classList.remove("hidden");
    } else {
      loginBtn.classList.remove("hidden");
      logoutBtn.classList.add("hidden");
    }
  }

  return {
    getAccessToken,
    getRefreshToken,
    setTokens,
    clearTokens,
    isAuthenticated,
    login,
    refreshAccessToken,
    logout,
    logoutAndRedirect,
    syncHeaderAuthButtons,
  };
})();

const ApiHelper = (function () {
  async function request(path, options = {}) {
    const headers = Object.assign(
      { "Content-Type": "application/json" },
      options.headers || {}
    );

    const token = AuthHelper.getAccessToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    let response = await fetch(path, Object.assign({}, options, { headers }));

    if (response.status === 401 && token) {
      const newAccess = await AuthHelper.refreshAccessToken();
      if (newAccess) {
        headers.Authorization = `Bearer ${newAccess}`;
        response = await fetch(path, Object.assign({}, options, { headers }));
      }
    }

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || `Request failed (${response.status})`);
    }

    if (response.status === 204) return null;
    return response.json();
  }

  return {
    request,
    get: (path) => request(path),
    post: (path, body) => request(path, { method: "POST", body: JSON.stringify(body) }),
    put: (path, body) => request(path, { method: "PUT", body: JSON.stringify(body) }),
    patch: (path, body) => request(path, { method: "PATCH", body: JSON.stringify(body) }),
    delete: (path) => request(path, { method: "DELETE" }),
  };
})();

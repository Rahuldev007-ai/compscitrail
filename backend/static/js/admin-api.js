/* Admin API wrapper around ApiHelper (Bearer JWT) */
const AdminApi = (function () {
  const BASE = "/api/web-admin/";

  return {
    getOverview: () => ApiHelper.get(BASE + "stats/overview/"),
    getTraffic: (range) => ApiHelper.get(BASE + "stats/traffic/?range=" + encodeURIComponent(range || "7d")),
    getAudience: () => ApiHelper.get(BASE + "stats/audience/"),
    getContentStats: () => ApiHelper.get(BASE + "stats/content/"),
    getLearningStats: () => ApiHelper.get(BASE + "stats/learning/"),
    getLiveFeed: (since) => ApiHelper.get(BASE + "live/feed/" + (since ? "?since=" + encodeURIComponent(since) : "")),
    getNotifications: () => ApiHelper.get(BASE + "notifications/"),
    markNotificationsRead: () => ApiHelper.post(BASE + "notifications/mark_read/", {}),
    getSettings: () => ApiHelper.get(BASE + "settings/"),
    saveSettings: (settings) => ApiHelper.patch(BASE + "settings/", { settings: settings }),
    getActivity: (qs) => ApiHelper.get(BASE + "activity/" + (qs || "")),
    getUsers: (qs) => ApiHelper.get(BASE + "users/" + (qs || "")),
    toggleUserActive: (id) => ApiHelper.post(BASE + "users/" + id + "/toggle_active/", {}),
    toggleUserStaff: (id) => ApiHelper.post(BASE + "users/" + id + "/toggle_staff/", {}),
    getMessages: (qs) => ApiHelper.get(BASE + "messages/" + (qs || "")),
    patchMessage: (id, data) => ApiHelper.patch(BASE + "messages/" + id + "/", data),
    getTracks: () => ApiHelper.get(BASE + "tracks/"),
    saveTrack: (id, data) => id ? ApiHelper.patch(BASE + "tracks/" + id + "/", data) : ApiHelper.post(BASE + "tracks/", data),
    deleteTrack: (id) => ApiHelper.delete(BASE + "tracks/" + id + "/"),
    saveTopic: (id, data) => id ? ApiHelper.patch(BASE + "topics/" + id + "/", data) : ApiHelper.post(BASE + "topics/", data),
    deleteTopic: (id) => ApiHelper.delete(BASE + "topics/" + id + "/"),
    getAnnouncements: () => ApiHelper.get(BASE + "announcements/"),
    saveAnnouncement: (id, data) => id ? ApiHelper.patch(BASE + "announcements/" + id + "/", data) : ApiHelper.post(BASE + "announcements/", data),
  };
})();

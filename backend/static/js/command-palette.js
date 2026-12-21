/* Ctrl+K Command Palette for quick admin navigation */
const CommandPalette = (function () {
  const LINKS = [
    { label: "Overview", url: "/web-admin/" },
    { label: "Analytics", url: "/web-admin/analytics/" },
    { label: "Users Directory", url: "/web-admin/users/" },
    { label: "Curriculum Manager", url: "/web-admin/curriculum/" },
    { label: "Content Manager (Guides, Resources, FAQs)", url: "/web-admin/content/" },
    { label: "Messages Inbox", url: "/web-admin/messages/" },
    { label: "Site Settings", url: "/web-admin/settings/" },
    { label: "Activity Log", url: "/web-admin/activity/" },
    { label: "View Public Site", url: "/" },
  ];

  function render(query) {
    const list = document.getElementById("cmd-results");
    if (!list) return;
    const q = (query || "").trim().toLowerCase();
    const matches = LINKS.filter(function (l) {
      return !q || l.label.toLowerCase().includes(q);
    });
    list.innerHTML = matches
      .map(function (m) {
        return `<a href="${m.url}" class="cmd-item"><span>${m.label}</span><span class="muted">${m.url}</span></a>`;
      })
      .join("");
  }

  function open() {
    const dlg = document.getElementById("cmd-palette-dialog");
    const input = document.getElementById("cmd-search-input");
    if (!dlg) return;
    render("");
    dlg.showModal();
    if (input) {
      input.value = "";
      input.focus();
    }
  }

  function init() {
    const input = document.getElementById("cmd-search-input");
    if (input) {
      input.addEventListener("input", function () {
        render(input.value);
      });
    }
    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        open();
      }
    });
  }

  return { init, open };
})();

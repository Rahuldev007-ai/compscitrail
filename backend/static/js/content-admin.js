/* Dynamic Content Manager (/web-admin/content/) */
const ContentAdmin = (function () {
  let activeTab = "guides";
  let items = [];
  let selectedIds = new Set();
  let searchQuery = "";
  let filterStatus = "";
  let sortField = "";
  let currentPage = 1;
  let searchTimer = null;

  const ENDPOINTS = {
    guides: "/api/web-admin/content/guides/",
    resources: "/api/web-admin/content/resources/",
    faqs: "/api/web-admin/content/faqs/",
    announcements: "/api/web-admin/content/announcements/",
    pages: "/api/web-admin/content/pages/",
  };

  function setTab(tab) {
    activeTab = ENDPOINTS[tab] ? tab : "guides";
    window.location.hash = activeTab;
    selectedIds.clear();
    currentPage = 1;
    searchQuery = "";
    filterStatus = "";
    sortField = "";

    const sInput = document.getElementById("content-search");
    if (sInput) sInput.value = "";

    document.querySelectorAll(".tab-btn").forEach(function (b) {
      const isCur = b.getAttribute("data-tab") === activeTab;
      b.classList.toggle("is-active", isCur);
      b.setAttribute("aria-selected", String(isCur));
    });

    const isPages = activeTab === "pages";
    document.getElementById("content-toolbar").classList.toggle("hidden", isPages);
    document.getElementById("content-table-card").classList.toggle("hidden", isPages);
    document.getElementById("content-pages-panel").classList.toggle("hidden", !isPages);
    document.getElementById("content-new-btn").classList.toggle("hidden", isPages);
    updateBulkBar();
    load();
  }

  function updateBulkBar() {
    const bar = document.getElementById("content-bulk-bar");
    const cnt = document.getElementById("content-bulk-count");
    if (!bar || !cnt) return;
    cnt.textContent = selectedIds.size + " selected";
    bar.classList.toggle("hidden", selectedIds.size === 0);
  }

  async function load() {
    if (activeTab === "pages") {
      await loadPagesSettings();
      return;
    }

    const head = document.getElementById("content-head");
    const body = document.getElementById("content-body");
    const cols = activeTab === "guides" ? 7 : 6;
    body.innerHTML = SkeletonUI.tableRows(cols, 8);

    const params = new URLSearchParams();
    if (searchQuery) params.set("q", searchQuery);
    if (filterStatus) {
      if (activeTab === "guides") params.set("status", filterStatus);
      else if (activeTab === "resources") params.set("type", filterStatus);
      else if (activeTab === "faqs") params.set("group", filterStatus);
      else if (activeTab === "announcements") params.set("tag", filterStatus);
    }
    if (sortField) params.set("ordering", sortField);
    params.set("page", String(currentPage));

    try {
      const data = await ApiHelper.get(ENDPOINTS[activeTab] + "?" + params.toString(), { silentToast: true });
      items = data.results || data || [];
      renderTable(head, body);
    } catch (err) {
      body.innerHTML = SkeletonUI.errorRow(cols, err.message, "ContentAdmin.load()");
    }
  }

  function renderTable(head, body) {
    if (activeTab === "guides") {
      head.innerHTML = `<tr>
        <th><input type="checkbox" aria-label="Select all" onchange="ContentAdmin.toggleSelectAll(this.checked)"/></th>
        <th class="sortable-th" onclick="ContentAdmin.sortBy('title')">Title</th>
        <th>Category</th>
        <th class="sortable-th" onclick="ContentAdmin.sortBy('status')">Status</th>
        <th>Updated By</th>
        <th>Actions</th>
      </tr>`;
    } else if (activeTab === "resources") {
      head.innerHTML = `<tr>
        <th><input type="checkbox" aria-label="Select all" onchange="ContentAdmin.toggleSelectAll(this.checked)"/></th>
        <th class="sortable-th" onclick="ContentAdmin.sortBy('title')">Title</th>
        <th>Type</th>
        <th>Level</th>
        <th>Updated By</th>
        <th>Actions</th>
      </tr>`;
    } else if (activeTab === "faqs") {
      head.innerHTML = `<tr>
        <th><input type="checkbox" aria-label="Select all" onchange="ContentAdmin.toggleSelectAll(this.checked)"/></th>
        <th>Order</th>
        <th class="sortable-th" onclick="ContentAdmin.sortBy('question')">Question</th>
        <th>Group</th>
        <th>Updated By</th>
        <th>Actions</th>
      </tr>`;
    } else {
      head.innerHTML = `<tr>
        <th><input type="checkbox" aria-label="Select all" onchange="ContentAdmin.toggleSelectAll(this.checked)"/></th>
        <th class="sortable-th" onclick="ContentAdmin.sortBy('title')">Title</th>
        <th>Tag</th>
        <th>Active</th>
        <th>Updated By</th>
        <th>Actions</th>
      </tr>`;
    }

    if (!items.length) {
      body.innerHTML = `<tr><td colspan="6" class="empty-cell">
        <h3 style="margin-bottom:0.5rem;">No <span class="em">${activeTab}</span> yet</h3>
        <button type="button" class="btn btn-primary btn--sm" onclick="ContentAdmin.openCreate()">Create first ${activeTab.slice(0, -1)}</button>
      </td></tr>`;
      return;
    }

    body.innerHTML = items.map(function (item) {
      const checked = selectedIds.has(item.id) ? "checked" : "";
      const cb = `<input type="checkbox" ${checked} onchange="ContentAdmin.toggleRow(${item.id}, this.checked)"/>`;
      const actions = `
        <button type="button" class="btn-text-link" onclick="ContentAdmin.openEdit(${item.id})">Edit</button> &middot;
        <button type="button" class="btn-text-link" onclick="ContentAdmin.duplicate(${item.id})">Duplicate</button> &middot;
        <button type="button" class="btn-text-link" style="color:var(--danger);" onclick="ContentAdmin.remove(${item.id})">Delete</button>
      `;

      if (activeTab === "guides") {
        return `<tr data-id="${item.id}">
          <td>${cb}</td>
          <td data-label="Title"><strong>${UIHelper.escapeHtml(item.title)}</strong><div class="muted" style="font-size:12px;">/${UIHelper.escapeHtml(item.slug)}/</div></td>
          <td data-label="Category"><span class="badge">${UIHelper.escapeHtml(item.category_name || "—")}</span></td>
          <td data-label="Status"><span class="badge badge--accent">${UIHelper.escapeHtml(item.status)}</span></td>
          <td data-label="Updated By">${UIHelper.escapeHtml(item.updated_by_username || "—")}</td>
          <td data-label="Actions">${actions}</td>
        </tr>`;
      }
      if (activeTab === "resources") {
        return `<tr data-id="${item.id}">
          <td>${cb}</td>
          <td data-label="Title"><strong>${UIHelper.escapeHtml(item.title)}</strong></td>
          <td data-label="Type"><span class="badge badge--accent">${UIHelper.escapeHtml(item.type)}</span></td>
          <td data-label="Level">${UIHelper.escapeHtml(item.level)}</td>
          <td data-label="Updated By">${UIHelper.escapeHtml(item.updated_by_username || "—")}</td>
          <td data-label="Actions">${actions}</td>
        </tr>`;
      }
      if (activeTab === "faqs") {
        return `<tr data-id="${item.id}" class="faq-drag-row">
          <td>${cb}</td>
          <td data-label="Order"><span class="drag-handle" title="Drag to reorder">::</span> ${item.order}</td>
          <td data-label="Question">${UIHelper.escapeHtml(item.question)}</td>
          <td data-label="Group"><span class="badge">${UIHelper.escapeHtml(item.group)}</span></td>
          <td data-label="Updated By">${UIHelper.escapeHtml(item.updated_by_username || "—")}</td>
          <td data-label="Actions">${actions}</td>
        </tr>`;
      }
      return `<tr data-id="${item.id}">
        <td>${cb}</td>
        <td data-label="Title"><strong>${UIHelper.escapeHtml(item.title)}</strong></td>
        <td data-label="Tag"><span class="badge badge--accent">${UIHelper.escapeHtml(item.tag)}</span></td>
        <td data-label="Active">${item.is_active ? "Yes" : "No"}</td>
        <td data-label="Updated By">${UIHelper.escapeHtml(item.updated_by_username || "—")}</td>
        <td data-label="Actions">${actions}</td>
      </tr>`;
    }).join("");

    if (activeTab === "faqs") {
      DragSort.attach(body, "tr.faq-drag-row", async function (orderedIds) {
        try {
          await ApiHelper.post("/api/web-admin/content/faqs/reorder/", { ids: orderedIds });
          toast.success("FAQ order saved.");
          load();
        } catch (err) {
          toast.error("Failed to save order.");
          load();
        }
      });
    }
  }

  async function loadPagesSettings() {
    const panel = document.getElementById("content-pages-panel");
    panel.innerHTML = SkeletonUI.formFields(5);
    try {
      const data = await ApiHelper.get(ENDPOINTS.pages);
      const rows = data.results || [];
      panel.innerHTML = `
        <form id="pages-settings-form" class="card">
          <div class="profile-grid">
            ${rows.map(function (r) {
              const val = typeof r.value === "boolean" ? (r.value ? "true" : "false") : String(r.value ?? "");
              return `<div class="form-field">
                <label class="form-label" for="pg-${r.key}">${UIHelper.escapeHtml(r.key.replace(/_/g, " "))}</label>
                <input id="pg-${r.key}" name="${r.key}" class="form-input" value="${UIHelper.escapeHtml(val)}" />
                <span id="err-dlg-${r.key}" class="form-error field-err hidden"></span>
              </div>`;
            }).join("")}
          </div>
          <div style="display:flex;gap:0.75rem;margin-top:1rem;">
            <button type="submit" class="btn btn-primary btn--md">Save Pages Settings</button>
            <button type="button" class="btn btn-secondary btn--md" onclick="ContentAdmin.resetPages()">Reset to Default</button>
          </div>
        </form>`;

      document.getElementById("pages-settings-form").addEventListener("submit", async function (e) {
        e.preventDefault();
        const form = e.target;
        CrudHelper.clearFormErrors(form);
        const raw = Object.fromEntries(new FormData(form).entries());
        Object.keys(raw).forEach(function (k) {
          if (raw[k] === "true") raw[k] = true;
          else if (raw[k] === "false") raw[k] = false;
        });
        try {
          await ApiHelper.patch(ENDPOINTS.pages, { settings: raw }, { silentToast: true });
          toast.success("Pages settings updated.");
        } catch (err) {
          const cnt = CrudHelper.mapValidationErrors(form, err.data);
          toast.warning(cnt ? `Please fix ${cnt} field(s).` : err.message);
        }
      });
    } catch (err) {
      panel.innerHTML = `<div class="card"><p class="form-error">${UIHelper.escapeHtml(err.message)}</p><button class="btn btn-secondary btn--sm" onclick="ContentAdmin.load()">Retry</button></div>`;
    }
  }

  async function resetPages() {
    await ApiHelper.post(ENDPOINTS.pages, {});
    toast.info("Pages settings reset to defaults.");
    loadPagesSettings();
  }

  function openFormDialog(item) {
    const dlg = document.getElementById("content-dialog");
    const titleEl = document.getElementById("content-dialog-title");
    const bodyEl = document.getElementById("content-dialog-body");
    titleEl.textContent = item ? "Edit " + activeTab.slice(0, -1) : "New " + activeTab.slice(0, -1);

    const cats = window.GUIDE_CATEGORIES || [];
    let html = "";
    if (activeTab === "guides") {
      const catOpts = cats.map(function (c) {
        return `<option value="${c.id}" ${item?.category === c.id ? "selected" : ""}>${UIHelper.escapeHtml(c.name)}</option>`;
      }).join("");
      html = `
        <form id="crud-form">
          <div class="profile-grid">
            <div class="form-field"><label class="form-label">Title (5-120)</label><input id="f-title" name="title" class="form-input" value="${UIHelper.escapeHtml(item?.title || "")}" required/><span id="err-dlg-title" class="form-error field-err hidden"></span></div>
            <div class="form-field"><label class="form-label">Slug</label><input id="f-slug" name="slug" class="form-input" value="${UIHelper.escapeHtml(item?.slug || "")}" required/><span id="err-dlg-slug" class="form-error field-err hidden"></span></div>
          </div>
          <div class="profile-grid">
            <div class="form-field"><label class="form-label">Category</label><select name="category" class="form-input" required>${catOpts}</select><span id="err-dlg-category" class="form-error field-err hidden"></span></div>
            <div class="form-field"><label class="form-label">Status</label>
              <select name="status" class="form-input">
                <option value="draft" ${item?.status === "draft" ? "selected" : ""}>Draft</option>
                <option value="scheduled" ${item?.status === "scheduled" ? "selected" : ""}>Scheduled</option>
                <option value="published" ${(!item || item?.status === "published") ? "selected" : ""}>Published</option>
              </select>
            </div>
          </div>
          <div class="form-field"><label class="form-label">Excerpt (20-240)</label><input name="excerpt" class="form-input" value="${UIHelper.escapeHtml(item?.excerpt || "")}" required/><span id="err-dlg-excerpt" class="form-error field-err hidden"></span></div>
          <div class="editor-split">
            <div class="form-field"><label class="form-label">Body (min 100 chars)</label><textarea id="g-body-in" name="body" rows="6" class="form-input" required>${UIHelper.escapeHtml(item?.body || "<h2>Introduction</h2><p>Write your Computing Science guide content here with clear examples and invariants.</p>")}</textarea><span id="err-dlg-body" class="form-error field-err hidden"></span></div>
            <div><span class="form-label">Live Preview</span><div id="g-body-prev" class="card" style="min-height:150px;margin-top:0.4rem;"></div></div>
          </div>
          <div style="display:flex;gap:1rem;align-items:center;margin-bottom:1rem;">
            <label style="display:flex;align-items:center;gap:0.4rem;"><input type="checkbox" name="is_featured" ${item?.is_featured ? "checked" : ""}/> Featured Guide</label>
          </div>
          <button type="submit" class="btn btn-primary btn--md btn--full">Save Guide</button>
        </form>`;
    } else if (activeTab === "resources") {
      html = `
        <form id="crud-form">
          <div class="form-field"><label class="form-label">Title (3-100)</label><input name="title" class="form-input" value="${UIHelper.escapeHtml(item?.title || "")}" required/><span id="err-dlg-title" class="form-error field-err hidden"></span></div>
          <div class="form-field"><label class="form-label">URL (http/https)</label><input name="url" type="url" class="form-input" value="${UIHelper.escapeHtml(item?.url || "https://")}" required/><span id="err-dlg-url" class="form-error field-err hidden"></span></div>
          <div class="profile-grid">
            <div class="form-field"><label class="form-label">Type</label>
              <select name="type" class="form-input">
                <option value="cheat_sheet" ${item?.type === "cheat_sheet" ? "selected" : ""}>Cheat sheet</option>
                <option value="tool" ${item?.type === "tool" ? "selected" : ""}>Tool</option>
                <option value="book" ${item?.type === "book" ? "selected" : ""}>Book</option>
                <option value="practice" ${item?.type === "practice" ? "selected" : ""}>Practice site</option>
                <option value="video" ${item?.type === "video" ? "selected" : ""}>Video</option>
              </select>
            </div>
            <div class="form-field"><label class="form-label">Level</label>
              <select name="level" class="form-input">
                <option value="beginner" ${item?.level === "beginner" ? "selected" : ""}>Beginner</option>
                <option value="intermediate" ${item?.level === "intermediate" ? "selected" : ""}>Intermediate</option>
                <option value="advanced" ${item?.level === "advanced" ? "selected" : ""}>Advanced</option>
              </select>
            </div>
          </div>
          <div class="form-field"><label class="form-label">Description (10-200)</label><textarea name="description" rows="3" class="form-input" required>${UIHelper.escapeHtml(item?.description || "")}</textarea><span id="err-dlg-description" class="form-error field-err hidden"></span></div>
          <button type="submit" class="btn btn-primary btn--md btn--full">Save Resource</button>
        </form>`;
    } else if (activeTab === "faqs") {
      html = `
        <form id="crud-form">
          <div class="form-field"><label class="form-label">Question (10-200)</label><input name="question" class="form-input" value="${UIHelper.escapeHtml(item?.question || "")}" required/><span id="err-dlg-question" class="form-error field-err hidden"></span></div>
          <div class="form-field"><label class="form-label">Answer (20-1000)</label><textarea name="answer" rows="4" class="form-input" required>${UIHelper.escapeHtml(item?.answer || "")}</textarea><span id="err-dlg-answer" class="form-error field-err hidden"></span></div>
          <div class="profile-grid">
            <div class="form-field"><label class="form-label">Group</label>
              <select name="group" class="form-input">
                <option value="account" ${item?.group === "account" ? "selected" : ""}>Account</option>
                <option value="learning" ${item?.group === "learning" ? "selected" : ""}>Learning</option>
                <option value="technical" ${item?.group === "technical" ? "selected" : ""}>Technical</option>
                <option value="privacy" ${item?.group === "privacy" ? "selected" : ""}>Privacy</option>
              </select>
            </div>
            <div class="form-field"><label class="form-label">Order</label><input name="order" type="number" min="0" class="form-input" value="${item?.order ?? 0}"/><span id="err-dlg-order" class="form-error field-err hidden"></span></div>
          </div>
          <button type="submit" class="btn btn-primary btn--md btn--full">Save FAQ</button>
        </form>`;
    } else {
      html = `
        <form id="crud-form">
          <div class="form-field"><label class="form-label">Title (5-100)</label><input name="title" class="form-input" value="${UIHelper.escapeHtml(item?.title || "")}" required/><span id="err-dlg-title" class="form-error field-err hidden"></span></div>
          <div class="form-field"><label class="form-label">Body (10-500)</label><textarea name="summary" rows="4" class="form-input" required>${UIHelper.escapeHtml(item?.summary || "")}</textarea><span id="err-dlg-summary" class="form-error field-err hidden"></span></div>
          <div class="profile-grid">
            <div class="form-field"><label class="form-label">Tag</label>
              <select name="tag" class="form-input">
                <option value="new" ${item?.tag === "new" ? "selected" : ""}>New</option>
                <option value="improved" ${item?.tag === "improved" ? "selected" : ""}>Improved</option>
                <option value="fix" ${item?.tag === "fix" ? "selected" : ""}>Fix</option>
              </select>
            </div>
            <div class="form-field" style="display:flex;align-items:center;gap:1rem;padding-top:1.5rem;">
              <label><input type="checkbox" name="is_pinned" ${item?.is_pinned ? "checked" : ""}/> Pinned (max 3)</label>
              <label><input type="checkbox" name="is_active" ${(!item || item?.is_active) ? "checked" : ""}/> Active</label>
            </div>
          </div>
          <span id="err-dlg-is_pinned" class="form-error field-err hidden"></span>
          <button type="submit" class="btn btn-primary btn--md btn--full">Save Announcement</button>
        </form>`;
    }

    bodyEl.innerHTML = html;
    dlg.showModal();

    if (activeTab === "guides") {
      const bIn = document.getElementById("g-body-in");
      const bPrev = document.getElementById("g-body-prev");
      bPrev.innerHTML = bIn.value;
      bIn.addEventListener("input", function () { bPrev.innerHTML = bIn.value; });
      if (!item) {
        const tIn = document.getElementById("f-title");
        const sIn = document.getElementById("f-slug");
        tIn.addEventListener("input", function () {
          sIn.value = tIn.value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
        });
      }
    }

    document.getElementById("crud-form").addEventListener("submit", async function (e) {
      e.preventDefault();
      const form = e.target;
      CrudHelper.clearFormErrors(form);
      const payload = Object.fromEntries(new FormData(form).entries());
      form.querySelectorAll('input[type="checkbox"]').forEach(function (cb) {
        payload[cb.name] = cb.checked;
      });
      if (item && item.version) payload.version = item.version;

      try {
        if (item) {
          await ApiHelper.patch(ENDPOINTS[activeTab] + item.id + "/", payload, { silentToast: true });
          toast.success("Updated successfully.");
        } else {
          await ApiHelper.post(ENDPOINTS[activeTab], payload, { silentToast: true });
          toast.success("Created successfully.");
        }
        dlg.close();
        load();
      } catch (err) {
        if (err.status === 409) {
          CrudHelper.showConflictDialog(err.message, function () {
            dlg.close();
            load();
          }, async function () {
            delete payload.version;
            await ApiHelper.patch(ENDPOINTS[activeTab] + item.id + "/", payload);
            dlg.close();
            toast.success("Overwritten.");
            load();
          });
          return;
        }
        const cnt = CrudHelper.mapValidationErrors(form, err.data);
        toast.warning(cnt ? `Please fix ${cnt} field(s).` : err.message);
      }
    });
  }

  return {
    init: function () {
      const hash = (window.location.hash || "").replace("#", "");
      const sInput = document.getElementById("content-search");
      if (sInput) {
        sInput.addEventListener("input", function () {
          clearTimeout(searchTimer);
          searchTimer = setTimeout(function () {
            searchQuery = sInput.value.trim();
            currentPage = 1;
            load();
          }, 320);
        });
      }
      document.querySelectorAll(".tab-btn").forEach(function (b) {
        b.addEventListener("click", function () { setTab(b.getAttribute("data-tab")); });
      });
      setTab(ENDPOINTS[hash] ? hash : "guides");
    },
    load,
    setTab,
    sortBy: function (field) {
      sortField = sortField === field ? "-" + field : field;
      load();
    },
    toggleRow: function (id, checked) {
      if (checked) selectedIds.add(id);
      else selectedIds.delete(id);
      updateBulkBar();
    },
    toggleSelectAll: function (checked) {
      selectedIds.clear();
      if (checked) items.forEach(function (i) { selectedIds.add(i.id); });
      renderTable(document.getElementById("content-head"), document.getElementById("content-body"));
      updateBulkBar();
    },
    bulkAction: async function (act) {
      if (!selectedIds.size) return;
      await ApiHelper.post(ENDPOINTS[activeTab] + "bulk/", { ids: Array.from(selectedIds), action: act });
      toast.success(`Bulk ${act} completed.`);
      selectedIds.clear();
      updateBulkBar();
      load();
    },
    openCreate: function () { openFormDialog(null); },
    openEdit: function (id) {
      const item = items.find(function (x) { return x.id === id; });
      if (item) openFormDialog(item);
    },
    duplicate: async function (id) {
      await ApiHelper.post(ENDPOINTS[activeTab] + id + "/duplicate/", {});
      toast.success("Duplicated.");
      load();
    },
    remove: async function (id) {
      const item = items.find(function (x) { return x.id === id; });
      const label = item ? (item.title || item.question || "#" + id) : "#" + id;
      await CrudHelper.softDeleteWithUndo(ENDPOINTS[activeTab], id, label, load);
    },
    resetPages,
  };
})();

document.addEventListener("DOMContentLoaded", ContentAdmin.init);

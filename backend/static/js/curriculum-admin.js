/* Dynamic Curriculum Manager (/web-admin/curriculum/) */
const CurriculumAdmin = (function () {
  let tracks = [];
  let topics = [];
  let selectedTrackId = null;
  let selectedTopicIds = new Set();

  async function loadTracks() {
    const list = document.getElementById("tracks-list");
    list.innerHTML = SkeletonUI.listItems(4);
    try {
      const data = await ApiHelper.get("/api/web-admin/curriculum/tracks/", { silentToast: true });
      tracks = data.results || data || [];
      if (!selectedTrackId && tracks.length) selectedTrackId = tracks[0].id;
      renderStats();
      renderTracks();
      if (selectedTrackId) await loadTopics(selectedTrackId);
      else document.getElementById("topics-body").innerHTML = '<tr><td colspan="5" class="empty-cell">Select or create a track.</td></tr>';
    } catch (err) {
      list.innerHTML = `<div class="card"><p class="form-error">${UIHelper.escapeHtml(err.message)}</p><button class="btn btn-secondary btn--sm" onclick="CurriculumAdmin.loadTracks()">Retry</button></div>`;
    }
  }

  function renderStats() {
    const totalTopics = tracks.reduce(function (s, t) { return s + (t.topics_count || 0); }, 0);
    const pubTracks = tracks.filter(function (t) { return t.is_published; }).length;
    document.getElementById("cur-stat-tracks").textContent = String(tracks.length);
    document.getElementById("cur-stat-topics").textContent = String(totalTopics);
    document.getElementById("cur-stat-published").textContent = String(pubTracks);
    document.getElementById("cur-stat-drafts").textContent = String(tracks.length - pubTracks);
  }

  function renderTracks() {
    const list = document.getElementById("tracks-list");
    if (!tracks.length) {
      list.innerHTML = '<div class="card" style="text-align:center;"><h3>No <span class="em">tracks</span> yet</h3><button class="btn btn-primary btn--sm" onclick="CurriculumAdmin.openTrackModal(null)">Create first track</button></div>';
      return;
    }

    list.innerHTML = tracks.map(function (t) {
      const active = t.id === selectedTrackId ? "is-selected" : "";
      return `<div class="card track-nav-item ${active}" data-id="${t.id}" onclick="CurriculumAdmin.selectTrack(${t.id})">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
          <strong><span class="drag-handle" title="Drag to reorder">::</span> ${UIHelper.escapeHtml(t.title)}</strong>
          <span class="badge ${t.is_published ? "badge--success" : ""}">${t.is_published ? "Published" : "Draft"}</span>
        </div>
        <div class="muted" style="font-size:12px;margin-top:0.3rem;">${t.topics_count || 0} topics &middot; ${UIHelper.escapeHtml(t.level)}</div>
        <div style="display:flex;gap:0.65rem;margin-top:0.6rem;" onclick="event.stopPropagation()">
          <button type="button" class="btn-text-link" onclick="CurriculumAdmin.openTrackModal(${t.id})">Edit</button>
          <button type="button" class="btn-text-link" style="color:var(--danger);" onclick="CurriculumAdmin.deleteTrack(${t.id})">Delete</button>
        </div>
      </div>`;
    }).join("");

    DragSort.attach(list, ".track-nav-item", async function (orderedIds) {
      try {
        await ApiHelper.post("/api/web-admin/curriculum/tracks/reorder/", { ids: orderedIds });
        toast.success("Tracks reordered.");
        loadTracks();
      } catch (_) {
        toast.error("Reorder failed.");
        loadTracks();
      }
    });
  }

  async function loadTopics(trackId) {
    const tbody = document.getElementById("topics-body");
    tbody.innerHTML = SkeletonUI.tableRows(5, 6);
    selectedTopicIds.clear();
    updateBulkBar();

    try {
      const data = await ApiHelper.get(`/api/web-admin/curriculum/topics/?track=${trackId}`, { silentToast: true });
      topics = data.results || data || [];
      renderTopics();
    } catch (err) {
      tbody.innerHTML = SkeletonUI.errorRow(5, err.message, `CurriculumAdmin.loadTopics(${trackId})`);
    }
  }

  function renderTopics() {
    const tbody = document.getElementById("topics-body");
    if (!topics.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-cell">
        <p class="muted" style="margin-bottom:0.5rem;">No topics in this track yet.</p>
        <button type="button" class="btn btn-primary btn--sm" onclick="CurriculumAdmin.openTopicModal(null)">Add first topic</button>
      </td></tr>`;
      return;
    }

    tbody.innerHTML = topics.map(function (tp) {
      const checked = selectedTopicIds.has(tp.id) ? "checked" : "";
      return `<tr data-id="${tp.id}" class="topic-drag-row">
        <td><input type="checkbox" ${checked} onchange="CurriculumAdmin.toggleTopic(${tp.id}, this.checked)"/></td>
        <td data-label="Order"><span class="drag-handle">::</span> ${tp.order}</td>
        <td data-label="Topic"><strong>${UIHelper.escapeHtml(tp.title)}</strong><div class="muted" style="font-size:12px;">${tp.duration_minutes}m &middot; Diff ${tp.difficulty}/5</div></td>
        <td data-label="Status"><span class="badge ${tp.is_published ? "badge--success" : ""}">${tp.is_published ? "Published" : "Draft"}</span></td>
        <td data-label="Actions">
          <button type="button" class="btn-text-link" onclick="CurriculumAdmin.openTopicModal(${tp.id})">Edit</button> &middot;
          <button type="button" class="btn-text-link" style="color:var(--danger);" onclick="CurriculumAdmin.deleteTopic(${tp.id})">Delete</button>
        </td>
      </tr>`;
    }).join("");

    DragSort.attach(tbody, "tr.topic-drag-row", async function (orderedIds) {
      try {
        await ApiHelper.post("/api/web-admin/curriculum/topics/reorder/", { ids: orderedIds });
        toast.success("Topics reordered.");
        loadTopics(selectedTrackId);
      } catch (_) {
        toast.error("Reorder failed.");
        loadTopics(selectedTrackId);
      }
    });
  }

  function updateBulkBar() {
    const bar = document.getElementById("topic-bulk-bar");
    const cnt = document.getElementById("topic-bulk-count");
    if (!bar || !cnt) return;
    cnt.textContent = selectedTopicIds.size + " selected";
    bar.classList.toggle("hidden", selectedTopicIds.size === 0);
  }

  function openTrackModal(trackId) {
    const item = trackId ? tracks.find(function (t) { return t.id === trackId; }) : null;
    const dlg = document.getElementById("curriculum-dialog");
    document.getElementById("curriculum-dialog-title").textContent = item ? "Edit Track" : "New Track";
    document.getElementById("curriculum-dialog-body").innerHTML = `
      <form id="track-crud-form">
        <div class="profile-grid">
          <div class="form-field"><label class="form-label">Title (3-80)</label><input id="tr-title" name="title" class="form-input" value="${UIHelper.escapeHtml(item?.title || "")}" required/><span id="err-dlg-title" class="form-error field-err hidden"></span></div>
          <div class="form-field"><label class="form-label">Slug</label><input id="tr-slug" name="slug" class="form-input" value="${UIHelper.escapeHtml(item?.slug || "")}" required/><span id="err-dlg-slug" class="form-error field-err hidden"></span></div>
        </div>
        <div class="form-field"><label class="form-label">Description (20-300)</label><textarea name="description" rows="3" class="form-input" required>${UIHelper.escapeHtml(item?.description || "")}</textarea><span id="err-dlg-description" class="form-error field-err hidden"></span></div>
        <div class="profile-grid">
          <div class="form-field"><label class="form-label">Level</label>
            <select name="level" class="form-input">
              <option value="beginner" ${item?.level === "beginner" ? "selected" : ""}>Beginner</option>
              <option value="intermediate" ${item?.level === "intermediate" ? "selected" : ""}>Intermediate</option>
              <option value="advanced" ${item?.level === "advanced" ? "selected" : ""}>Advanced</option>
            </select>
          </div>
          <div class="form-field"><label class="form-label">Estimated Hours</label><input name="estimated_hours" type="number" min="1" max="500" class="form-input" value="${item?.estimated_hours || 4}"/><span id="err-dlg-estimated_hours" class="form-error field-err hidden"></span></div>
        </div>
        <div class="form-field">
          <label><input type="checkbox" name="is_published" ${item?.is_published ? "checked" : ""}/> Published</label>
          <span id="err-dlg-is_published" class="form-error field-err hidden"></span>
        </div>
        <button type="submit" class="btn btn-primary btn--md btn--full">Save Track</button>
      </form>`;
    dlg.showModal();

    if (!item) {
      document.getElementById("tr-title").addEventListener("input", function (e) {
        document.getElementById("tr-slug").value = e.target.value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
      });
    }

    document.getElementById("track-crud-form").addEventListener("submit", async function (e) {
      e.preventDefault();
      const form = e.target;
      CrudHelper.clearFormErrors(form);
      const payload = Object.fromEntries(new FormData(form).entries());
      payload.is_published = form.querySelector('[name="is_published"]').checked;
      if (item) payload.version = item.version;

      try {
        if (item) await ApiHelper.patch(`/api/web-admin/curriculum/tracks/${item.id}/`, payload, { silentToast: true });
        else await ApiHelper.post("/api/web-admin/curriculum/tracks/", payload, { silentToast: true });
        dlg.close();
        toast.success("Track saved.");
        loadTracks();
      } catch (err) {
        const cnt = CrudHelper.mapValidationErrors(form, err.data);
        toast.warning(cnt ? `Please fix ${cnt} field(s).` : err.message);
      }
    });
  }

  function openTopicModal(topicId) {
    if (!selectedTrackId) {
      toast.warning("Select a track first.");
      return;
    }
    const item = topicId ? topics.find(function (t) { return t.id === topicId; }) : null;
    const dlg = document.getElementById("curriculum-dialog");
    document.getElementById("curriculum-dialog-title").textContent = item ? "Edit Topic" : "New Topic";
    document.getElementById("curriculum-dialog-body").innerHTML = `
      <form id="topic-crud-form">
        <input type="hidden" name="track" value="${item ? item.track : selectedTrackId}" />
        <div class="profile-grid">
          <div class="form-field"><label class="form-label">Title (3-100)</label><input id="tp-title" name="title" class="form-input" value="${UIHelper.escapeHtml(item?.title || "")}" required/><span id="err-dlg-title" class="form-error field-err hidden"></span></div>
          <div class="form-field"><label class="form-label">Slug</label><input id="tp-slug" name="slug" class="form-input" value="${UIHelper.escapeHtml(item?.slug || "")}" required/><span id="err-dlg-slug" class="form-error field-err hidden"></span></div>
        </div>
        <div class="form-field"><label class="form-label">Summary (10-240)</label><textarea name="summary" rows="2" class="form-input" required>${UIHelper.escapeHtml(item?.summary || "")}</textarea><span id="err-dlg-summary" class="form-error field-err hidden"></span></div>
        <div class="profile-grid">
          <div class="form-field"><label class="form-label">Difficulty (1-5)</label><input name="difficulty" type="number" min="1" max="5" class="form-input" value="${item?.difficulty || 2}"/><span id="err-dlg-difficulty" class="form-error field-err hidden"></span></div>
          <div class="form-field"><label class="form-label">Duration (min)</label><input name="duration_minutes" type="number" min="5" max="600" class="form-input" value="${item?.duration_minutes || 20}"/><span id="err-dlg-duration_minutes" class="form-error field-err hidden"></span></div>
        </div>
        <div class="form-field"><label><input type="checkbox" name="is_published" ${(!item || item?.is_published) ? "checked" : ""}/> Published</label></div>
        <button type="submit" class="btn btn-primary btn--md btn--full">Save Topic</button>
      </form>`;
    dlg.showModal();

    if (!item) {
      document.getElementById("tp-title").addEventListener("input", function (e) {
        document.getElementById("tp-slug").value = e.target.value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
      });
    }

    document.getElementById("topic-crud-form").addEventListener("submit", async function (e) {
      e.preventDefault();
      const form = e.target;
      CrudHelper.clearFormErrors(form);
      const payload = Object.fromEntries(new FormData(form).entries());
      payload.is_published = form.querySelector('[name="is_published"]').checked;
      if (item) payload.version = item.version;

      try {
        if (item) await ApiHelper.patch(`/api/web-admin/curriculum/topics/${item.id}/`, payload, { silentToast: true });
        else await ApiHelper.post("/api/web-admin/curriculum/topics/", payload, { silentToast: true });
        dlg.close();
        toast.success("Topic saved.");
        loadTracks();
      } catch (err) {
        const cnt = CrudHelper.mapValidationErrors(form, err.data);
        toast.warning(cnt ? `Please fix ${cnt} field(s).` : err.message);
      }
    });
  }

  async function deleteTrack(trackId) {
    const tr = tracks.find(function (t) { return t.id === trackId; });
    if (!tr) return;
    if ((tr.topics_count || 0) === 0) {
      await CrudHelper.softDeleteWithUndo("/api/web-admin/curriculum/tracks/", trackId, tr.title, loadTracks);
      return;
    }
    const dlg = document.getElementById("curriculum-dialog");
    document.getElementById("curriculum-dialog-title").textContent = "Delete Track with Topics";
    const others = tracks.filter(function (t) { return t.id !== trackId; });
    const opts = others.map(function (o) { return `<option value="${o.id}">${UIHelper.escapeHtml(o.title)}</option>`; }).join("");
    document.getElementById("curriculum-dialog-body").innerHTML = `
      <p class="muted"><strong>${UIHelper.escapeHtml(tr.title)}</strong> contains ${tr.topics_count} topic(s). Choose how to proceed:</p>
      <div style="display:flex;flex-direction:column;gap:0.75rem;">
        ${others.length ? `<div class="form-field"><label class="form-label">Move topics to</label><select id="move-target-track" class="form-input">${opts}</select></div>
        <button type="button" class="btn btn-secondary btn--md" onclick="CurriculumAdmin.confirmDeleteTrack(${trackId}, 'move_topics')">Move topics &amp; Delete Track</button>` : ""}
        <button type="button" class="btn btn-primary btn--md" style="background:var(--danger);border-color:var(--danger);" onclick="CurriculumAdmin.confirmDeleteTrack(${trackId}, 'delete_topics')">Delete topics too</button>
      </div>`;
    dlg.showModal();
  }

  async function confirmDeleteTrack(trackId, mode) {
    const target = document.getElementById("move-target-track")?.value || "";
    const qs = mode === "move_topics" ? `?mode=move_topics&target_track=${target}` : "?mode=delete_topics";
    await ApiHelper.delete(`/api/web-admin/curriculum/tracks/${trackId}/${qs}`);
    document.getElementById("curriculum-dialog").close();
    toast.success("Track deleted.");
    selectedTrackId = null;
    loadTracks();
  }

  function openImportModal() {
    const dlg = document.getElementById("curriculum-dialog");
    document.getElementById("curriculum-dialog-title").textContent = "Import Topics CSV";
    document.getElementById("curriculum-dialog-body").innerHTML = `
      <p class="muted" style="font-size:13px;">Columns: <code>track_slug,title,slug,summary,difficulty,duration_minutes,is_published</code></p>
      <textarea id="csv-import-text" rows="5" class="form-input" placeholder="python-foundations,Recursion,recursion,Functions calling themselves,3,30,true"></textarea>
      <div id="csv-preview-box" style="margin:0.75rem 0;"></div>
      <div style="display:flex;gap:0.65rem;">
        <button type="button" class="btn btn-secondary btn--sm" onclick="CurriculumAdmin.previewImport(false)">Preview</button>
        <button type="button" class="btn btn-primary btn--sm" onclick="CurriculumAdmin.previewImport(true)">Import Valid Rows</button>
      </div>`;
    dlg.showModal();
  }

  async function previewImport(commit) {
    const csv_text = document.getElementById("csv-import-text").value;
    const res = await ApiHelper.post("/api/web-admin/curriculum/topics/import_csv/", { csv_text, commit });
    if (commit) {
      document.getElementById("curriculum-dialog").close();
      toast.success(`Imported ${res.imported} topic(s).`);
      loadTracks();
    } else {
      document.getElementById("csv-preview-box").innerHTML = (res.rows || []).map(function (r) {
        return `<div class="live-feed-item"><span>Row ${r.row}: ${UIHelper.escapeHtml(r.title)}</span><span class="badge ${r.valid ? "badge--success" : ""}">${r.valid ? "Valid" : r.errors.join(", ")}</span></div>`;
      }).join("");
    }
  }

  return {
    init: loadTracks,
    loadTracks,
    loadTopics,
    selectTrack: function (id) {
      selectedTrackId = id;
      renderTracks();
      loadTopics(id);
    },
    toggleTopic: function (id, checked) {
      if (checked) selectedTopicIds.add(id);
      else selectedTopicIds.delete(id);
      updateBulkBar();
    },
    bulkTopics: async function (act) {
      if (!selectedTopicIds.size) return;
      await ApiHelper.post("/api/web-admin/curriculum/topics/bulk/", { ids: Array.from(selectedTopicIds), action: act });
      toast.success(`Bulk ${act} completed.`);
      loadTracks();
    },
    openTrackModal,
    openTopicModal,
    deleteTrack,
    confirmDeleteTrack,
    deleteTopic: async function (id) {
      const tp = topics.find(function (t) { return t.id === id; });
      await CrudHelper.softDeleteWithUndo("/api/web-admin/curriculum/topics/", id, tp?.title || "#" + id, loadTracks);
    },
    openImportModal,
    previewImport,
  };
})();

document.addEventListener("DOMContentLoaded", CurriculumAdmin.init);

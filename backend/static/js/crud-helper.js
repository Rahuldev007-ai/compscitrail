/* Shared CRUD validation, 409 conflict handling, soft-delete + 6s Undo, and dirty guard */
const CrudHelper = (function () {
  function clearFormErrors(form) {
    if (!form) return;
    form.querySelectorAll(".field-err").forEach(function (n) {
      n.textContent = "";
      n.classList.add("hidden");
    });
    form.querySelectorAll("[aria-invalid]").forEach(function (el) {
      el.removeAttribute("aria-invalid");
      el.removeAttribute("aria-describedby");
    });
  }

  function mapValidationErrors(form, data) {
    if (!form || !data || typeof data !== "object") return 0;
    let count = 0;
    let firstInvalid = null;

    Object.keys(data).forEach(function (field) {
      const msg = Array.isArray(data[field]) ? data[field].join(" ") : String(data[field]);
      const input = form.querySelector(`[name="${field}"]`);
      const errNode = form.querySelector(`#err-dlg-${field}`);
      if (input) {
        input.setAttribute("aria-invalid", "true");
        if (errNode) input.setAttribute("aria-describedby", errNode.id);
        if (!firstInvalid) firstInvalid = input;
      }
      if (errNode) {
        errNode.textContent = msg;
        errNode.classList.remove("hidden");
      }
      count += 1;
    });

    if (firstInvalid) firstInvalid.focus();
    return count;
  }

  async function softDeleteWithUndo(endpoint, id, label, onDone) {
    await ApiHelper.delete(`${endpoint}${id}/`);
    if (onDone) onDone();

    if (typeof window.toast !== "undefined") {
      toast.info(`Deleted "${label}".`, {
        duration: 6000,
        actionLabel: "Undo",
        onAction: async function () {
          await ApiHelper.post(`${endpoint}${id}/restore/`, {});
          toast.success(`Restored "${label}".`);
          if (onDone) onDone();
        },
      });
    }
  }

  function showConflictDialog(detail, onReload, onOverwrite) {
    const dlg = document.getElementById("conflict-dialog");
    const msg = document.getElementById("conflict-dialog-msg");
    if (!dlg || !msg) {
      toast.error(detail || "Conflict detected. Please reload.");
      return;
    }
    msg.textContent = detail || "This item was modified by another admin.";
    dlg.showModal();

    document.getElementById("conflict-reload-btn").onclick = function () {
      dlg.close();
      if (onReload) onReload();
    };
    document.getElementById("conflict-overwrite-btn").onclick = function () {
      dlg.close();
      if (onOverwrite) onOverwrite();
    };
  }

  return { clearFormErrors, mapValidationErrors, softDeleteWithUndo, showConflictDialog };
})();

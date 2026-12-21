/* Luxury accessible Selection Components (single, searchable, multi-select, segmented, radio-cards, DOB) */
const SelectHelper = (function () {
  function closeAll(except) {
    document.querySelectorAll(".cselect.is-open").forEach(function (wrap) {
      if (wrap !== except) {
        wrap.classList.remove("is-open", "is-up");
        const trig = wrap.querySelector(".cselect__trigger");
        if (trig) trig.setAttribute("aria-expanded", "false");
      }
    });
  }

  document.addEventListener("click", function (e) {
    if (!e.target.closest(".cselect")) closeAll(null);
  });

  function enhanceSingle(selectEl, extraOptions) {
    if (!selectEl) return null;
    if (extraOptions && extraOptions.length) {
      const currentVal = selectEl.value;
      const firstEmpty = selectEl.querySelector('option[value=""]');
      selectEl.innerHTML = "";
      if (firstEmpty) selectEl.appendChild(firstEmpty);
      extraOptions.forEach(function (opt) {
        const o = document.createElement("option");
        o.value = typeof opt === "string" ? opt : opt.value;
        o.textContent = typeof opt === "string" ? opt : opt.label;
        selectEl.appendChild(o);
      });
      if (currentVal) selectEl.value = currentVal;
    }

    let wrap = selectEl.nextElementSibling;
    if (!wrap || !wrap.classList.contains("cselect")) {
      wrap = document.createElement("div");
      wrap.className = "cselect";
      selectEl.parentNode.insertBefore(wrap, selectEl.nextSibling);
    }

    const searchable = selectEl.getAttribute("data-searchable") === "true";
    const placeholder = selectEl.getAttribute("data-placeholder") || "Select...";
    wrap.innerHTML = "";

    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "cselect__trigger";
    trigger.setAttribute("aria-haspopup", "listbox");
    trigger.setAttribute("aria-expanded", "false");
    if (selectEl.disabled) trigger.disabled = true;

    const triggerLabel = document.createElement("span");
    triggerLabel.className = "cselect__value";
    const chevron = document.createElement("span");
    chevron.innerHTML = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><polyline points="6 9 12 15 18 9"/></svg>';
    trigger.appendChild(triggerLabel);
    trigger.appendChild(chevron);

    const panel = document.createElement("div");
    panel.className = "cselect__panel";
    panel.setAttribute("role", "listbox");

    let searchInput = null;
    if (searchable) {
      searchInput = document.createElement("input");
      searchInput.type = "search";
      searchInput.className = "form-input cselect__search";
      searchInput.placeholder = "Search...";
      panel.appendChild(searchInput);
    }

    const listEl = document.createElement("div");
    listEl.className = "cselect__list";
    panel.appendChild(listEl);

    function syncLabel() {
      const sel = selectEl.options[selectEl.selectedIndex];
      triggerLabel.textContent = sel && sel.value ? sel.textContent : placeholder;
      triggerLabel.classList.toggle("muted", !sel || !sel.value);
    }

    function renderOptions(filterText) {
      const q = (filterText || "").trim().toLowerCase();
      listEl.innerHTML = "";
      let count = 0;

      Array.from(selectEl.options).forEach(function (opt) {
        if (!opt.value && placeholder) return;
        if (q && !opt.textContent.toLowerCase().includes(q)) return;
        count += 1;

        const item = document.createElement("button");
        item.type = "button";
        item.className = "cselect__option" + (opt.value === selectEl.value ? " is-selected" : "");
        item.setAttribute("role", "option");
        item.setAttribute("aria-selected", String(opt.value === selectEl.value));
        item.dataset.value = opt.value;
        item.innerHTML = `<span>${opt.textContent}</span>` +
          (opt.value === selectEl.value ? '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><polyline points="20 6 9 17 4 12"/></svg>' : "");

        item.addEventListener("click", function () {
          selectEl.value = opt.value;
          selectEl.dispatchEvent(new Event("change", { bubbles: true }));
          syncLabel();
          closeAll(null);
          trigger.focus();
        });
        listEl.appendChild(item);
      });

      if (count === 0) {
        const empty = document.createElement("div");
        empty.className = "cselect__empty";
        empty.textContent = "No results";
        listEl.appendChild(empty);
      }
    }

    function openPanel() {
      closeAll(wrap);
      renderOptions(searchInput ? searchInput.value : "");
      const rect = trigger.getBoundingClientRect();
      const spaceBelow = window.innerHeight - rect.bottom;
      wrap.classList.toggle("is-up", spaceBelow < 280 && rect.top > 280);
      wrap.classList.add("is-open");
      trigger.setAttribute("aria-expanded", "true");
      if (searchInput) searchInput.focus();
    }

    trigger.addEventListener("click", function () {
      if (wrap.classList.contains("is-open")) closeAll(null);
      else openPanel();
    });

    trigger.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown" || e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openPanel();
      } else if (e.key === "Escape") {
        closeAll(null);
      }
    });

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        renderOptions(searchInput.value);
      });
      searchInput.addEventListener("keydown", function (e) {
        if (e.key === "Escape") {
          closeAll(null);
          trigger.focus();
        }
      });
    }

    selectEl.addEventListener("change", syncLabel);
    syncLabel();
    wrap.appendChild(trigger);
    wrap.appendChild(panel);
    return { refresh: syncLabel };
  }

  function initSegmented(containerId, hiddenInputId, onChange) {
    const container = document.getElementById(containerId);
    const hidden = document.getElementById(hiddenInputId);
    if (!container || !hidden) return;

    function sync() {
      container.querySelectorAll(".seg-btn").forEach(function (btn) {
        const active = btn.getAttribute("data-value") === hidden.value;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", String(active));
      });
    }

    container.querySelectorAll(".seg-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        hidden.value = btn.getAttribute("data-value") || "";
        sync();
        if (onChange) onChange(hidden.value);
      });
    });

    return { sync: sync };
  }

  function initRadioCards(containerId, hiddenInputId, onChange) {
    const container = document.getElementById(containerId);
    const hidden = document.getElementById(hiddenInputId);
    if (!container || !hidden) return;

    function sync() {
      container.querySelectorAll(".radio-card").forEach(function (card) {
        const active = card.getAttribute("data-value") === hidden.value;
        card.classList.toggle("is-selected", active);
        card.setAttribute("aria-checked", String(active));
      });
    }

    container.querySelectorAll(".radio-card").forEach(function (card) {
      card.addEventListener("click", function () {
        hidden.value = card.getAttribute("data-value") || "";
        sync();
        if (onChange) onChange(hidden.value);
      });
    });

    return { sync: sync };
  }

  function initMultiSelect(opts) {
    const wrap = document.getElementById(opts.containerId);
    const input = document.getElementById(opts.inputId);
    const panel = document.getElementById(opts.panelId);
    const counter = document.getElementById(opts.counterId);
    const tagsEl = document.getElementById(opts.tagsId);
    const max = opts.max || 15;
    if (!wrap || !input || !panel || !tagsEl) return null;

    let suggestions = opts.suggestions || [];

    function render() {
      const selected = opts.getSelected();
      if (counter) counter.textContent = selected.length + " / " + max;

      tagsEl.innerHTML = selected.map(function (tag, idx) {
        return `<span class="tag-pill">${UIHelper.escapeHtml(tag)}
          <button type="button" aria-label="Remove ${UIHelper.escapeHtml(tag)}" data-remove-idx="${idx}">&times;</button>
        </span>`;
      }).join("");

      tagsEl.querySelectorAll("button[data-remove-idx]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          opts.onRemove(Number(btn.getAttribute("data-remove-idx")));
          render();
        });
      });

      const listHtml = suggestions.map(function (s) {
        const checked = selected.includes(s);
        return `<label class="mselect-opt">
          <input type="checkbox" value="${UIHelper.escapeHtml(s)}" ${checked ? "checked" : ""} />
          <span>${UIHelper.escapeHtml(s)}</span>
        </label>`;
      }).join("");

      panel.innerHTML = `
        <div class="mselect-actions">
          <button type="button" class="btn-text-link" data-act="all">Select all</button>
          <button type="button" class="btn-text-link" data-act="clear">Clear</button>
        </div>
        <div class="mselect-list">${listHtml}</div>
      `;

      panel.querySelectorAll('input[type="checkbox"]').forEach(function (cb) {
        cb.addEventListener("change", function () {
          if (cb.checked) opts.onAdd(cb.value, false);
          else {
            const idx = opts.getSelected().indexOf(cb.value);
            if (idx >= 0) opts.onRemove(idx);
          }
          render();
        });
      });

      panel.querySelector('[data-act="all"]').addEventListener("click", function () {
        suggestions.slice(0, max).forEach(function (s) { opts.onAdd(s, false); });
        render();
      });
      panel.querySelector('[data-act="clear"]').addEventListener("click", function () {
        opts.onClear();
        render();
      });
    }

    input.addEventListener("focus", function () {
      panel.classList.remove("hidden");
    });

    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === ",") {
        e.preventDefault();
        const val = input.value.trim().replace(/,+$/, "");
        if (val) {
          opts.onAdd(val, !suggestions.includes(val));
          input.value = "";
          render();
        }
      } else if (e.key === "Escape") {
        panel.classList.add("hidden");
      }
    });

    document.addEventListener("click", function (e) {
      if (!wrap.contains(e.target)) panel.classList.add("hidden");
    });

    return {
      setSuggestions: function (list) {
        suggestions = list || [];
        render();
      },
      render: render,
    };
  }

  function initDobSelects(hiddenId, dayId, monthId, yearId, onChange) {
    const hidden = document.getElementById(hiddenId);
    const dayEl = document.getElementById(dayId);
    const monthEl = document.getElementById(monthId);
    const yearEl = document.getElementById(yearId);
    const errEl = document.getElementById("err-date_of_birth");
    if (!hidden || !dayEl || !monthEl || !yearEl) return null;

    const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const now = new Date();
    const curYear = now.getFullYear();

    dayEl.innerHTML = '<option value="">Day</option>' + Array.from({ length: 31 }, function (_, i) {
      const v = String(i + 1).padStart(2, "0");
      return `<option value="${v}">${i + 1}</option>`;
    }).join("");

    monthEl.innerHTML = '<option value="">Month</option>' + months.map(function (m, i) {
      const v = String(i + 1).padStart(2, "0");
      return `<option value="${v}">${m}</option>`;
    }).join("");

    let yearsHtml = '<option value="">Year</option>';
    for (let y = curYear; y >= 1930; y -= 1) {
      yearsHtml += `<option value="${y}">${y}</option>`;
    }
    yearEl.innerHTML = yearsHtml;

    function syncFromParts() {
      if (errEl) errEl.classList.add("hidden");
      const d = dayEl.value, m = monthEl.value, y = yearEl.value;
      if (!d && !m && !y) {
        hidden.value = "";
        if (onChange) onChange();
        return;
      }
      if (!d || !m || !y) return;
      const iso = `${y}-${m}-${d}`;
      const dt = new Date(Number(y), Number(m) - 1, Number(d));
      const valid = dt.getFullYear() === Number(y) && dt.getMonth() === Number(m) - 1 && dt.getDate() === Number(d) && dt <= now;
      if (!valid) {
        if (errEl) {
          errEl.textContent = "Please select a valid date not in the future.";
          errEl.classList.remove("hidden");
        }
        return;
      }
      hidden.value = iso;
      if (onChange) onChange();
    }

    function syncToParts() {
      const val = hidden.value;
      if (!val) {
        dayEl.value = ""; monthEl.value = ""; yearEl.value = "";
        return;
      }
      const parts = val.split("-");
      if (parts.length === 3) {
        yearEl.value = parts[0];
        monthEl.value = parts[1];
        dayEl.value = parts[2];
      }
    }

    [dayEl, monthEl, yearEl].forEach(function (el) {
      el.addEventListener("change", syncFromParts);
    });

    return { syncToParts: syncToParts };
  }

  return { enhanceSingle, initSegmented, initRadioCards, initMultiSelect, initDobSelects };
})();

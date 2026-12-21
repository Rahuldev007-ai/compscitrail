/* Profile page state, luxury selections, dirty tracking, live preview, and API sync */
const ProfilePage = (function () {
  let initialData = null;
  let skills = [];
  let interests = [];
  let isDirty = false;

  let countryCtrl = null;
  let cityCtrl = null;
  let instCtrl = null;
  let genderCtrl = null;
  let eduCtrl = null;
  let paceCtrl = null;
  let visCtrl = null;
  let dobCtrl = null;
  let skillsCtrl = null;
  let interestsCtrl = null;

  const EDITABLE_SCALARS = [
    "display_name",
    "headline",
    "bio",
    "phone",
    "date_of_birth",
    "gender",
    "city",
    "country",
    "education_level",
    "institution",
    "field_of_study",
    "learning_goal",
    "learning_pace",
    "profile_visibility",
    "website",
    "github",
    "linkedin",
    "is_public_profile",
    "email_notifications",
  ];

  function el(id) {
    return document.getElementById(id);
  }

  function renderAvatarVisual(data) {
    const img = el("profile-avatar-img");
    const fallback = el("profile-avatar-initials");
    if (data.avatar_url) {
      img.src = data.avatar_url;
      img.classList.remove("hidden");
      fallback.classList.add("hidden");
    } else {
      img.classList.add("hidden");
      fallback.textContent = data.initials || "CS";
      fallback.classList.remove("hidden");
    }
  }

  function renderBanner(data) {
    renderAvatarVisual(data);
    el("banner-name").textContent = data.display_name || data.username || "Learner";
    el("banner-username").textContent = "@" + (data.username || "");
    el("banner-headline").textContent = data.headline || "Add a headline to describe what you are learning";
    el("banner-role").textContent = data.role || "learner";
    el("banner-joined").textContent = data.date_joined
      ? "Member since " + new Date(data.date_joined).toLocaleDateString()
      : "";

    const pct = data.profile_completion || 0;
    el("completion-pct").textContent = pct + "% complete";
    el("completion-bar-fill").style.width = pct + "%";

    const missingList = el("completion-missing");
    const missing = data.missing_fields || [];
    missingList.innerHTML = missing.length
      ? missing.map(function (m) {
          return `<button type="button" class="chip" onclick="ProfilePage.scrollToSection('${m.section}')">+ ${UIHelper.escapeHtml(m.label)}</button>`;
        }).join("")
      : '<span class="badge badge--success">Profile complete</span>';
  }

  function updatePreview() {
    el("prev-name").textContent = el("f-display_name").value.trim() || (initialData && initialData.username) || "Learner";
    el("prev-headline").textContent = el("f-headline").value.trim() || "Computing Science Learner";
    el("prev-bio").textContent = el("f-bio").value.trim() || "Your short bio will appear here.";
    const loc = [el("f-city").value.trim(), el("f-country").value.trim()].filter(Boolean).join(", ");
    el("prev-location").textContent = loc || "Location not set";
    el("prev-skills").innerHTML = skills.map(function (s) {
      return `<span class="badge badge--accent">${UIHelper.escapeHtml(s)}</span>`;
    }).join("") || '<span class="muted" style="font-size:0.85rem;">No skills added yet</span>';
  }

  function populateForm(data) {
    initialData = JSON.parse(JSON.stringify(data));
    skills = Array.isArray(data.skills) ? data.skills.slice() : [];
    interests = Array.isArray(data.interests) ? data.interests.slice() : [];

    EDITABLE_SCALARS.forEach(function (field) {
      const input = el("f-" + field);
      if (!input) return;
      if (input.type === "checkbox") {
        input.checked = Boolean(data[field]);
      } else {
        input.value = data[field] == null ? "" : String(data[field]);
      }
    });

    el("f-username").value = data.username || "";
    el("f-email-display").value = data.email || "";
    el("f-role").value = data.role || "learner";
    el("bio-count").textContent = String((data.bio || "").length);

    if (countryCtrl) countryCtrl.refresh();
    if (cityCtrl) cityCtrl.refresh();
    if (instCtrl) instCtrl.refresh();
    if (genderCtrl) genderCtrl.sync();
    if (eduCtrl) eduCtrl.sync();
    if (paceCtrl) paceCtrl.sync();
    if (visCtrl) visCtrl.sync();
    if (dobCtrl) dobCtrl.syncToParts();
    if (skillsCtrl) skillsCtrl.render();
    if (interestsCtrl) interestsCtrl.render();

    renderBanner(data);
    updatePreview();
    setDirty(false);
  }

  function getChangedPayload() {
    const diff = {};
    EDITABLE_SCALARS.forEach(function (field) {
      const input = el("f-" + field);
      if (!input) return;
      const val = input.type === "checkbox" ? input.checked : input.value;
      const orig = initialData[field] == null ? "" : initialData[field];
      const normVal = input.type === "checkbox" ? Boolean(val) : (val === "" && field === "date_of_birth" ? null : val);
      const normOrig = input.type === "checkbox" ? Boolean(orig) : (orig === "" && field === "date_of_birth" ? null : orig);
      if (normVal !== normOrig) {
        diff[field] = normVal;
      }
    });

    if (JSON.stringify(skills) !== JSON.stringify(initialData.skills || [])) {
      diff.skills = skills;
    }
    if (JSON.stringify(interests) !== JSON.stringify(initialData.interests || [])) {
      diff.interests = interests;
    }
    return diff;
  }

  function setDirty(flag) {
    isDirty = flag;
    el("floating-save-bar").classList.toggle("hidden", !flag);
  }

  function markDirty() {
    if (!initialData) return;
    const diff = getChangedPayload();
    setDirty(Object.keys(diff).length > 0);
    updatePreview();
  }

  async function saveChanges() {
    const payload = getChangedPayload();
    if (!Object.keys(payload).length) {
      toast.info("Nothing to save.");
      setDirty(false);
      return;
    }

    document.querySelectorAll(".field-err").forEach(function (n) { n.classList.add("hidden"); });
    const btn = el("save-changes-btn");
    btn.disabled = true;
    btn.textContent = "Saving...";

    try {
      const updated = await ApiHelper.patch("/api/accounts/me/", payload, { silentToast: true });
      populateForm(updated);
      toast.success("Profile updated successfully.");
      window.dispatchEvent(new CustomEvent("profile:updated", { detail: updated }));
    } catch (err) {
      const data = err.data || {};
      const keys = Object.keys(data);
      if (err.status === 400 && keys.length) {
        toast.warning(`Please fix ${keys.length} field${keys.length > 1 ? "s" : ""}.`);
        let firstErrEl = null;
        keys.forEach(function (k) {
          const errNode = el("err-" + k);
          if (errNode) {
            errNode.textContent = Array.isArray(data[k]) ? data[k].join(" ") : data[k];
            errNode.classList.remove("hidden");
            if (!firstErrEl) firstErrEl = errNode;
          }
        });
        if (firstErrEl) firstErrEl.scrollIntoView({ behavior: "smooth", block: "center" });
      } else if (!err.status) {
        toast.error("Network error while saving.", {
          actionLabel: "Retry",
          onAction: saveChanges,
        });
      } else {
        toast.error(err.message);
      }
    } finally {
      btn.disabled = false;
      btn.textContent = "Save changes";
    }
  }

  function discardChanges() {
    if (initialData) {
      populateForm(initialData);
      toast.info("Unsaved changes discarded.");
    }
  }

  function copyProfileLink() {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(window.location.href);
      toast.info("Link copied.");
    }
  }

  function scrollToSection(sectionId) {
    const sec = el("sec-" + sectionId);
    if (sec) sec.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function init() {
    if (!AuthHelper.isAuthenticated()) {
      window.location.href = "/login/?next=/panel/profile/";
      return;
    }

    if (new URLSearchParams(window.location.search).get("demo") === "toast") {
      const demo = el("toast-demo-card");
      if (demo) demo.classList.remove("hidden");
    }

    let refData = { countries: [], cities: [], institutions: [], skills: [], interests: [] };
    try {
      const res = await fetch("/static/data/countries.json");
      if (res.ok) refData = await res.json();
    } catch (_) {}

    countryCtrl = SelectHelper.enhanceSingle(el("f-country"), refData.countries);
    cityCtrl = SelectHelper.enhanceSingle(el("f-city"), refData.cities);
    instCtrl = SelectHelper.enhanceSingle(el("f-institution"), refData.institutions);
    genderCtrl = SelectHelper.initSegmented("gender-segmented", "f-gender", markDirty);
    eduCtrl = SelectHelper.initSegmented("edu-segmented", "f-education_level", markDirty);
    paceCtrl = SelectHelper.initRadioCards("pace-cards", "f-learning_pace", markDirty);
    visCtrl = SelectHelper.initRadioCards("visibility-cards", "f-profile_visibility", function (v) {
      el("f-is_public_profile").checked = v === "public";
      markDirty();
    });
    dobCtrl = SelectHelper.initDobSelects("f-date_of_birth", "dob-day", "dob-month", "dob-year", markDirty);

    skillsCtrl = SelectHelper.initMultiSelect({
      containerId: "skills-mselect",
      inputId: "skills-input",
      panelId: "skills-panel",
      counterId: "skills-counter",
      tagsId: "skills-tags",
      suggestions: refData.skills,
      max: 15,
      getSelected: () => skills,
      onAdd: function (val, isCustom) {
        if (skills.length >= 15) {
          toast.warning("Skills limit (15) reached.");
          return;
        }
        if (!skills.includes(val)) {
          skills.push(val);
          if (isCustom) toast.info(`Added custom skill "${val}".`);
          markDirty();
        }
      },
      onRemove: function (idx) {
        skills.splice(idx, 1);
        markDirty();
      },
      onClear: function () {
        skills = [];
        markDirty();
      },
    });

    interestsCtrl = SelectHelper.initMultiSelect({
      containerId: "interests-mselect",
      inputId: "interests-input",
      panelId: "interests-panel",
      counterId: "interests-counter",
      tagsId: "interests-tags",
      suggestions: refData.interests,
      max: 15,
      getSelected: () => interests,
      onAdd: function (val, isCustom) {
        if (interests.length >= 15) {
          toast.warning("Interests limit (15) reached.");
          return;
        }
        if (!interests.includes(val)) {
          interests.push(val);
          if (isCustom) toast.info(`Added custom interest "${val}".`);
          markDirty();
        }
      },
      onRemove: function (idx) {
        interests.splice(idx, 1);
        markDirty();
      },
      onClear: function () {
        interests = [];
        markDirty();
      },
    });

    AvatarCropper.init(function (updated) {
      populateForm(updated);
      window.dispatchEvent(new CustomEvent("profile:updated", { detail: updated }));
    });

    try {
      const me = await ApiHelper.get("/api/accounts/me/");
      el("profile-skeleton").classList.add("hidden");
      el("profile-loaded").classList.remove("hidden");
      populateForm(me);
    } catch (err) {
      toast.error(err.message);
    }

    EDITABLE_SCALARS.forEach(function (field) {
      const input = el("f-" + field);
      if (!input) return;
      input.addEventListener(input.type === "checkbox" || input.tagName === "SELECT" ? "change" : "input", function () {
        if (field === "bio") el("bio-count").textContent = String(input.value.length);
        if (field === "is_public_profile") {
          el("f-profile_visibility").value = input.checked ? "public" : "private";
          if (visCtrl) visCtrl.sync();
        }
        markDirty();
      });
    });

    window.addEventListener("beforeunload", function (e) {
      if (isDirty) {
        e.preventDefault();
        e.returnValue = "";
      }
    });

    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        if (isDirty) saveChanges();
      }
    });
  }

  return { init, saveChanges, discardChanges, scrollToSection, copyProfileLink };
})();

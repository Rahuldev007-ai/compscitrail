/* Vanilla JS circular avatar cropper with drag/keyboard pan, zoom, and client validation */
const AvatarCropper = (function () {
  let img = null;
  let zoom = 1;
  let offsetX = 0;
  let offsetY = 0;
  let dragging = false;
  let startX = 0;
  let startY = 0;
  let onSavedCb = null;

  function canvasEl() {
    return document.getElementById("crop-canvas");
  }

  function draw() {
    const canvas = canvasEl();
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const size = canvas.width;
    ctx.clearRect(0, 0, size, size);

    if (!img) {
      ctx.fillStyle = "#EFEDE8";
      ctx.fillRect(0, 0, size, size);
      return;
    }

    const baseScale = Math.max(size / img.width, size / img.height);
    const scale = baseScale * zoom;
    const drawW = img.width * scale;
    const drawH = img.height * scale;
    const x = (size - drawW) / 2 + offsetX;
    const y = (size - drawH) / 2 + offsetY;

    ctx.save();
    ctx.beginPath();
    ctx.arc(size / 2, size / 2, size / 2, 0, Math.PI * 2);
    ctx.clip();
    ctx.drawImage(img, x, y, drawW, drawH);
    ctx.restore();
  }

  function loadFile(file) {
    const errEl = document.getElementById("avatar-crop-error");
    if (errEl) errEl.classList.add("hidden");

    if (!file) return;
    const validTypes = ["image/jpeg", "image/png", "image/webp"];
    if (!validTypes.includes(file.type)) {
      if (errEl) {
        errEl.textContent = "Please choose a JPG, PNG, or WebP image.";
        errEl.classList.remove("hidden");
      }
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      if (errEl) {
        errEl.textContent = "Image must be 2 MB or smaller.";
        errEl.classList.remove("hidden");
      }
      return;
    }

    const reader = new FileReader();
    reader.onload = function (ev) {
      const loaded = new Image();
      loaded.onload = function () {
        if (loaded.width < 200 || loaded.height < 200) {
          if (errEl) {
            errEl.textContent = "Image must be at least 200x200 pixels.";
            errEl.classList.remove("hidden");
          }
          return;
        }
        img = loaded;
        zoom = 1;
        offsetX = 0;
        offsetY = 0;
        const slider = document.getElementById("crop-zoom");
        if (slider) slider.value = "1";
        document.getElementById("crop-stage").classList.remove("hidden");
        document.getElementById("crop-save-btn").disabled = false;
        draw();
      };
      loaded.src = ev.target.result;
    };
    reader.readAsDataURL(file);
  }

  async function saveCropped() {
    const saveBtn = document.getElementById("crop-save-btn");
    const errEl = document.getElementById("avatar-crop-error");
    if (!img) return;

    const out = document.createElement("canvas");
    out.width = 512;
    out.height = 512;
    const ctx = out.getContext("2d");
    const previewSize = canvasEl().width || 240;
    const ratio = 512 / previewSize;
    const baseScale = Math.max(512 / img.width, 512 / img.height);
    const scale = baseScale * zoom;
    const drawW = img.width * scale;
    const drawH = img.height * scale;
    const x = (512 - drawW) / 2 + offsetX * ratio;
    const y = (512 - drawH) / 2 + offsetY * ratio;
    ctx.drawImage(img, x, y, drawW, drawH);

    saveBtn.disabled = true;
    saveBtn.textContent = "Uploading...";
    const handle = typeof toast !== "undefined" ? toast.loading("Uploading photo...") : null;

    out.toBlob(async function (blob) {
      try {
        const fd = new FormData();
        fd.append("avatar", blob, "avatar.jpg");
        const updated = await ApiHelper.upload("/api/accounts/me/avatar/", fd, { silentToast: true });
        document.getElementById("avatar-dialog").close();
        if (handle) handle.success("Photo updated.");
        else UIHelper.showToast("Photo updated.", "success");
        if (onSavedCb) onSavedCb(updated);
      } catch (err) {
        if (handle) handle.error(err.message);
        if (errEl) {
          errEl.textContent = err.message;
          errEl.classList.remove("hidden");
        }
      } finally {
        saveBtn.disabled = false;
        saveBtn.textContent = "Save photo";
      }
    }, "image/jpeg", 0.9);
  }

  async function removePhoto() {
    let cachedBlob = null;
    const currentImg = document.getElementById("profile-avatar-img");
    if (currentImg && !currentImg.classList.contains("hidden") && currentImg.src) {
      try {
        const r = await fetch(currentImg.src);
        if (r.ok) cachedBlob = await r.blob();
      } catch (_) {}
    }

    const updated = await ApiHelper.delete("/api/accounts/me/avatar/");
    document.getElementById("avatar-dialog").close();
    if (onSavedCb) onSavedCb(updated);

    if (typeof toast !== "undefined") {
      toast.info("Photo removed.", {
        duration: 5000,
        actionLabel: cachedBlob ? "Undo" : "",
        onAction: cachedBlob
          ? async function () {
              const fd = new FormData();
              fd.append("avatar", cachedBlob, "restored.jpg");
              const restored = await ApiHelper.upload("/api/accounts/me/avatar/", fd);
              if (onSavedCb) onSavedCb(restored);
              toast.success("Photo restored.");
            }
          : null,
      });
    }
  }

  function init(onSaved) {
    onSavedCb = onSaved;
    const dropZone = document.getElementById("avatar-drop-zone");
    const fileInput = document.getElementById("avatar-file-input");
    const zoomSlider = document.getElementById("crop-zoom");
    const canvas = canvasEl();
    if (!dropZone || !fileInput || !canvas) return;

    dropZone.addEventListener("click", function () { fileInput.click(); });
    dropZone.addEventListener("dragover", function (e) {
      e.preventDefault();
      dropZone.classList.add("is-dragover");
    });
    dropZone.addEventListener("dragleave", function () {
      dropZone.classList.remove("is-dragover");
    });
    dropZone.addEventListener("drop", function (e) {
      e.preventDefault();
      dropZone.classList.remove("is-dragover");
      if (e.dataTransfer.files[0]) loadFile(e.dataTransfer.files[0]);
    });
    fileInput.addEventListener("change", function () {
      if (fileInput.files[0]) loadFile(fileInput.files[0]);
    });

    if (zoomSlider) {
      zoomSlider.addEventListener("input", function () {
        zoom = Number(zoomSlider.value) || 1;
        draw();
      });
    }

    canvas.addEventListener("mousedown", function (e) {
      dragging = true;
      startX = e.clientX - offsetX;
      startY = e.clientY - offsetY;
    });
    window.addEventListener("mousemove", function (e) {
      if (!dragging) return;
      offsetX = e.clientX - startX;
      offsetY = e.clientY - startY;
      draw();
    });
    window.addEventListener("mouseup", function () { dragging = false; });

    canvas.addEventListener("keydown", function (e) {
      const step = 8;
      if (e.key === "ArrowLeft") { offsetX -= step; draw(); }
      if (e.key === "ArrowRight") { offsetX += step; draw(); }
      if (e.key === "ArrowUp") { offsetY -= step; draw(); }
      if (e.key === "ArrowDown") { offsetY += step; draw(); }
    });
  }

  return { init, saveCropped, removePhoto };
})();

/* 3-Step OTP Forgot Password Flow */
const ForgotPasswordFlow = (function () {
  const STATE_KEY = "compscitrail_fp_state";
  let currentStep = 1;
  let identifier = "";
  let resetToken = "";
  let expiryEnd = 0;
  let cooldownEnd = 0;
  let timerId = null;

  function saveState() {
    sessionStorage.setItem(
      STATE_KEY,
      JSON.stringify({ step: currentStep, identifier: identifier, expiryEnd: expiryEnd, cooldownEnd: cooldownEnd })
    );
  }

  function clearState() {
    sessionStorage.removeItem(STATE_KEY);
  }

  function goStep(step) {
    currentStep = step;
    [1, 2, 3].forEach(function (n) {
      const form = document.getElementById("otp-step-" + n);
      const dot = document.getElementById("ind-" + n);
      if (form) form.classList.toggle("hidden", n !== step);
      if (dot) {
        dot.classList.toggle("is-active", n === step);
        dot.classList.toggle("is-done", n < step);
      }
    });
    document.getElementById("otp-step-success").classList.add("hidden");

    if (step === 1) {
      clearInterval(timerId);
      const el = document.getElementById("otp-identifier");
      if (el) el.focus();
    } else if (step === 2) {
      const firstBox = document.querySelector(".otp-box");
      if (firstBox) firstBox.focus();
      startTimers();
    } else if (step === 3) {
      clearInterval(timerId);
      const p1 = document.getElementById("otp-new-pass1");
      if (p1) p1.focus();
    }
    saveState();
  }

  function startTimers() {
    clearInterval(timerId);
    const expLabel = document.getElementById("otp-expiry-timer");
    const resendBtn = document.getElementById("otp-resend-btn");

    function tick() {
      const now = Date.now();
      const expLeft = Math.max(0, Math.floor((expiryEnd - now) / 1000));
      const cdLeft = Math.max(0, Math.floor((cooldownEnd - now) / 1000));

      if (expLabel) {
        const mm = String(Math.floor(expLeft / 60)).padStart(2, "0");
        const ss = String(expLeft % 60).padStart(2, "0");
        expLabel.textContent = expLeft > 0 ? `Code expires in ${mm}:${ss}` : "Code expired";
      }

      if (resendBtn) {
        resendBtn.disabled = cdLeft > 0;
        resendBtn.textContent = cdLeft > 0 ? `Resend code (${cdLeft}s)` : "Resend code";
      }
    }

    tick();
    timerId = setInterval(tick, 1000);
  }

  function getOtpValue() {
    return Array.from(document.querySelectorAll(".otp-box"))
      .map(function (b) { return b.value.trim(); })
      .join("");
  }

  function setupOtpBoxes() {
    const boxes = Array.from(document.querySelectorAll(".otp-box"));
    boxes.forEach(function (box, idx) {
      box.addEventListener("input", function () {
        box.value = box.value.replace(/[^0-9]/g, "").slice(0, 1);
        if (box.value && idx < boxes.length - 1) {
          boxes[idx + 1].focus();
        }
        if (getOtpValue().length === 6) {
          submitVerify();
        }
      });

      box.addEventListener("keydown", function (e) {
        if (e.key === "Backspace" && !box.value && idx > 0) {
          boxes[idx - 1].focus();
        } else if (e.key === "ArrowLeft" && idx > 0) {
          boxes[idx - 1].focus();
        } else if (e.key === "ArrowRight" && idx < boxes.length - 1) {
          boxes[idx + 1].focus();
        }
      });

      box.addEventListener("paste", function (e) {
        e.preventDefault();
        const text = (e.clipboardData || window.clipboardData).getData("text").replace(/[^0-9]/g, "").slice(0, 6);
        text.split("").forEach(function (ch, i) {
          if (boxes[i]) boxes[i].value = ch;
        });
        if (text.length === 6) submitVerify();
      });
    });
  }

  async function submitRequest(isResend) {
    const err = document.getElementById("err-step-1");
    const btn = document.getElementById(isResend ? "otp-resend-btn" : "otp-send-btn");
    if (!isResend) {
      identifier = document.getElementById("otp-identifier").value.trim();
    }
    if (!identifier) {
      err.textContent = "Please enter your username or email.";
      err.classList.remove("hidden");
      return;
    }
    err.classList.add("hidden");
    LoaderHelper.setLoading(btn, true, isResend ? "Resending..." : "Sending...");

    try {
      const res = await LoaderHelper.fetchWithTimeout(
        isResend ? "/api/auth/password-reset/resend/" : "/api/auth/password-reset/request/",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ identifier: identifier }),
        }
      );

      if (res.status === 429) {
        const wait = res.data.retry_after || 60;
        toast.warning(`Too many attempts. Try again in ${wait}s.`);
        return;
      }
      if (!res.ok) {
        throw new Error(res.data.detail || "Unable to send code.");
      }

      expiryEnd = Date.now() + 300 * 1000;
      cooldownEnd = Date.now() + (res.data.cooldown || 60) * 1000;
      toast.info(isResend ? "Code resent." : "Code sent.");
      goStep(2);
    } catch (ex) {
      const msg = ex.name === "AbortError" ? "Request timed out." : ex.message;
      toast.error(msg, { actionLabel: "Retry", onAction: function () { submitRequest(isResend); } });
    } finally {
      LoaderHelper.setLoading(btn, false);
    }
  }

  async function submitVerify() {
    const otp = getOtpValue();
    const err = document.getElementById("err-step-2");
    const btn = document.getElementById("otp-verify-btn");
    const grid = document.getElementById("otp-boxes");
    if (otp.length !== 6) {
      err.textContent = "Please enter all 6 digits.";
      err.classList.remove("hidden");
      return;
    }
    err.classList.add("hidden");
    LoaderHelper.setLoading(btn, true, "Verifying...");
    document.querySelectorAll(".otp-box").forEach(function (b) { b.disabled = true; });

    try {
      const res = await LoaderHelper.fetchWithTimeout("/api/auth/password-reset/verify/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ identifier: identifier, otp: otp }),
      });

      if (res.status === 429) {
        err.textContent = res.data.detail || "Too many attempts. Please request a new code.";
        err.classList.remove("hidden");
        toast.warning("Too many attempts.");
        return;
      }
      if (!res.ok) {
        grid.classList.add("is-shaking");
        setTimeout(function () { grid.classList.remove("is-shaking"); }, 400);
        err.textContent = res.data.detail || "Invalid or expired code.";
        err.classList.remove("hidden");
        toast.error("Invalid code.");
        return;
      }

      resetToken = res.data.reset_token;
      toast.success("Code verified.");
      goStep(3);
    } catch (ex) {
      toast.error(ex.name === "AbortError" ? "Request timed out." : ex.message, {
        actionLabel: "Retry",
        onAction: submitVerify,
      });
    } finally {
      LoaderHelper.setLoading(btn, false);
      document.querySelectorAll(".otp-box").forEach(function (b) { b.disabled = false; });
    }
  }

  async function submitConfirm() {
    const p1 = document.getElementById("otp-new-pass1").value;
    const p2 = document.getElementById("otp-new-pass2").value;
    const err = document.getElementById("err-step-3");
    const btn = document.getElementById("otp-confirm-btn");
    err.classList.add("hidden");

    if (p1 !== p2) {
      err.textContent = "Passwords do not match.";
      err.classList.remove("hidden");
      return;
    }

    LoaderHelper.setLoading(btn, true, "Updating...");
    LoaderHelper.showOverlay("Updating password...");

    try {
      const res = await LoaderHelper.fetchWithTimeout("/api/auth/password-reset/confirm/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reset_token: resetToken, new_password: p1, new_password2: p2 }),
      });

      if (!res.ok) {
        const msg = res.data.detail || (res.data.new_password && res.data.new_password.join(" ")) || "Unable to reset password.";
        err.textContent = msg;
        err.classList.remove("hidden");
        return;
      }

      clearState();
      toast.success("Password updated.");
      [1, 2, 3].forEach(function (n) { document.getElementById("otp-step-" + n).classList.add("hidden"); });
      document.getElementById("otp-step-success").classList.remove("hidden");
      const loginUrl = "/login/?identifier=" + encodeURIComponent(identifier);
      document.getElementById("otp-login-now").href = loginUrl;
      setTimeout(function () { window.location.href = loginUrl; }, 3000);
    } catch (ex) {
      toast.error(ex.message);
    } finally {
      LoaderHelper.hideOverlay();
      LoaderHelper.setLoading(btn, false);
    }
  }

  function init() {
    setupOtpBoxes();

    const p1 = document.getElementById("otp-new-pass1");
    if (p1 && typeof RegisterHelper !== "undefined") {
      p1.addEventListener("input", function () {
        RegisterHelper.updateStrengthUI(p1.value, "fp");
      });
    }

    document.getElementById("otp-step-1").addEventListener("submit", function (e) {
      e.preventDefault();
      submitRequest(false);
    });
    document.getElementById("otp-step-2").addEventListener("submit", function (e) {
      e.preventDefault();
      submitVerify();
    });
    document.getElementById("otp-resend-btn").addEventListener("click", function () {
      submitRequest(true);
    });
    document.getElementById("otp-step-3").addEventListener("submit", function (e) {
      e.preventDefault();
      submitConfirm();
    });

    try {
      const saved = JSON.parse(sessionStorage.getItem(STATE_KEY) || "null");
      if (saved && saved.step === 2 && saved.identifier && saved.expiryEnd > Date.now()) {
        identifier = saved.identifier;
        expiryEnd = saved.expiryEnd;
        cooldownEnd = saved.cooldownEnd || 0;
        document.getElementById("otp-identifier").value = identifier;
        goStep(2);
      } else {
        clearState();
      }
    } catch (_) {
      clearState();
    }
  }

  return { init, goStep };
})();

/* Registration form validation, strength meter, availability checks, and submit */
const RegisterHelper = (function () {
  function debounce(fn, delay) {
    let timer = null;
    return function () {
      const args = arguments;
      clearTimeout(timer);
      timer = setTimeout(function () {
        fn.apply(null, args);
      }, delay);
    };
  }

  function evaluateStrength(password) {
    const rules = {
      length: password.length >= 8,
      letter: /[A-Za-z]/.test(password),
      number: /[0-9]/.test(password),
      notCommon: !["password", "12345678", "qwerty123", "admin123"].includes(password.toLowerCase()),
    };
    const score = Object.values(rules).filter(Boolean).length;
    return { score: score, rules: rules };
  }

  function updateStrengthUI(password, prefix) {
    const res = evaluateStrength(password);
    for (let i = 1; i <= 4; i += 1) {
      const seg = document.getElementById(prefix + "-seg-" + i);
      if (seg) seg.classList.toggle("is-filled", i <= res.score);
    }
    const map = [
      ["rule-length", res.rules.length],
      ["rule-letter", res.rules.letter],
      ["rule-number", res.rules.number],
      ["rule-common", res.rules.notCommon],
    ];
    map.forEach(function (item) {
      const el = document.getElementById(prefix + "-" + item[0]);
      if (el) el.classList.toggle("is-met", item[1]);
    });
  }

  function togglePasswordVisibility(inputId, btn) {
    const input = document.getElementById(inputId);
    if (!input) return;
    const isHidden = input.type === "password";
    input.type = isHidden ? "text" : "password";
    btn.textContent = isHidden ? "Hide" : "Show";
  }

  function setFieldError(field, msg) {
    const el = document.getElementById("err-" + field);
    if (!el) return;
    if (msg) {
      el.textContent = Array.isArray(msg) ? msg.join(" ") : msg;
      el.classList.remove("hidden");
    } else {
      el.textContent = "";
      el.classList.add("hidden");
    }
  }

  function init() {
    if (AuthHelper.isAuthenticated()) {
      AuthHelper.redirectAfterAuth("/panel/");
      return;
    }

    const form = document.getElementById("register-form");
    const displayNameEl = document.getElementById("reg-display-name");
    const usernameEl = document.getElementById("reg-username");
    const emailEl = document.getElementById("reg-email");
    const passEl = document.getElementById("reg-password");
    const pass2El = document.getElementById("reg-password2");
    const submitBtn = document.getElementById("reg-submit-btn");
    const globalErr = document.getElementById("reg-global-error");
    if (!form) return;

    function blockDigits(inputEl, fieldName, label) {
      if (!inputEl) return;
      inputEl.addEventListener("keydown", function (e) {
        if (e.key.length === 1 && /[0-9]/.test(e.key)) {
          e.preventDefault();
          setFieldError(fieldName, label + " cannot contain digits.");
        }
      });
      inputEl.addEventListener("input", function () {
        if (/[0-9]/.test(inputEl.value)) {
          inputEl.value = inputEl.value.replace(/[0-9]/g, "");
          setFieldError(fieldName, label + " cannot contain digits.");
        } else {
          setFieldError(fieldName, "");
        }
      });
    }

    blockDigits(displayNameEl, "display_name", "Full name");
    blockDigits(usernameEl, "username", "Username");

    if (passEl) {
      passEl.addEventListener("input", function () {
        updateStrengthUI(passEl.value, "reg");
      });
    }

    const checkUsername = debounce(async function () {
      const val = usernameEl.value.trim();
      const status = document.getElementById("avail-username");
      if (!val || !status) return;
      status.textContent = "Checking...";
      status.className = "muted";
      try {
        const res = await fetch("/api/auth/check-username/?u=" + encodeURIComponent(val));
        const data = await res.json();
        status.textContent = data.available ? "Username available" : "Username already taken";
        status.className = data.available ? "form-success" : "form-error";
      } catch (_) {
        status.textContent = "";
      }
    }, 400);

    const checkEmail = debounce(async function () {
      const val = emailEl.value.trim();
      const status = document.getElementById("avail-email");
      if (!val || !val.includes("@") || !status) return;
      status.textContent = "Checking...";
      status.className = "muted";
      try {
        const res = await fetch("/api/auth/check-email/?e=" + encodeURIComponent(val));
        const data = await res.json();
        status.textContent = data.available ? "Email available" : "Email already registered";
        status.className = data.available ? "form-success" : "form-error";
      } catch (_) {
        status.textContent = "";
      }
    }, 400);

    if (usernameEl) usernameEl.addEventListener("input", checkUsername);
    if (emailEl) emailEl.addEventListener("input", checkEmail);

    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (submitBtn.disabled) return;
      globalErr.classList.add("hidden");
      ["display_name", "username", "email", "password", "password2", "accept_terms"].forEach(function (f) {
        setFieldError(f, "");
      });

      const payload = {
        display_name: document.getElementById("reg-display-name").value.trim(),
        username: usernameEl.value.trim(),
        email: emailEl.value.trim().toLowerCase(),
        password: passEl.value,
        password2: pass2El.value,
        accept_terms: document.getElementById("reg-terms").checked,
      };

      submitBtn.disabled = true;
      const origLabel = submitBtn.textContent;
      submitBtn.textContent = "Creating account...";

      try {
        const response = await fetch("/api/auth/register/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await response.json().catch(function () { return {}; });

        if (!response.ok) {
          let mapped = false;
          Object.keys(data).forEach(function (key) {
            if (document.getElementById("err-" + key)) {
              setFieldError(key, data[key]);
              mapped = true;
            }
          });
          if (!mapped) {
            globalErr.textContent = data.detail || "Registration failed. Please check your inputs.";
            globalErr.classList.remove("hidden");
          }
          return;
        }

        if (data.access && data.refresh) {
          AuthHelper.saveTokens(data.access, data.refresh);
          UIHelper.showToast("Welcome to CompSciTrail!", "success");
          const next = new URLSearchParams(window.location.search).get("next");
          AuthHelper.redirectAfterAuth(next && next.startsWith("/") && !next.startsWith("//") ? next : "/welcome/");
        } else {
          UIHelper.showToast(data.detail || "Check your email to verify your account.", "success");
        }
      } catch (err) {
        globalErr.textContent = err.message;
        globalErr.classList.remove("hidden");
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = origLabel;
      }
    });
  }

  return { init, updateStrengthUI, togglePasswordVisibility };
})();

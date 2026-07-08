(function () {
  const LOCK_SVG =
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8h-1V6a5 5 0 0 0-10 0v2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10a2 2 0 0 0-2-2zm-7 8.73V17a1 1 0 1 1 2 0v-.27a2 2 0 1 1-2 0zM9 8V6a3 3 0 0 1 6 0v2H9z"/></svg>';

  let swaggerUi = null;

  function isAuthenticated() {
    return Boolean(sessionStorage.getItem("expense_tracker_token"));
  }

  function setLocksAuthenticated(authenticated) {
    document.querySelectorAll(".opblock-lock-indicator").forEach((el) => {
      el.classList.toggle("authenticated", authenticated);
    });
  }

  function injectLockIcons() {
    document.querySelectorAll(".opblock-summary-control").forEach((control) => {
      if (control.querySelector(".opblock-lock-indicator")) {
        return;
      }

      const lock = document.createElement("span");
      lock.className = "opblock-lock-indicator";
      lock.innerHTML = LOCK_SVG;
      lock.title = "Authentication required";

      const method = control.querySelector(".opblock-summary-method");
      if (method) {
        control.insertBefore(lock, method);
      } else {
        control.prepend(lock);
      }
    });

    setLocksAuthenticated(isAuthenticated());
  }

  function applySwaggerToken(token) {
    if (!swaggerUi || !token) {
      return;
    }

    swaggerUi.authActions.authorize({
      BearerAuth: {
        name: "BearerAuth",
        schema: {
          type: "http",
          scheme: "bearer",
          bearerFormat: "JWT",
        },
        value: token,
      },
    });
  }

  function restoreSession() {
    const token = sessionStorage.getItem("expense_tracker_token");
    if (token) {
      applySwaggerToken(token);
      setLocksAuthenticated(true);
    }
  }

  function openModal() {
    document.getElementById("auth-modal-overlay").classList.add("open");
    document.getElementById("auth-error").classList.remove("visible");
    document.getElementById("auth-error").textContent = "";
  }

  function closeModal() {
    document.getElementById("auth-modal-overlay").classList.remove("open");
  }

  async function handleAuthorize(event) {
    event.preventDefault();

    const email = document.getElementById("auth-email").value.trim();
    const password = document.getElementById("auth-password").value;
    const errorEl = document.getElementById("auth-error");
    const submitBtn = document.getElementById("auth-submit-btn");

    errorEl.classList.remove("visible");
    submitBtn.disabled = true;

    try {
      const response = await fetch("/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });

      const body = await response.json().catch(() => ({}));

      if (!response.ok) {
        errorEl.textContent = body.detail || "Login failed. Check your credentials.";
        errorEl.classList.add("visible");
        return;
      }

      const token = body.access_token;
      sessionStorage.setItem("expense_tracker_token", token);
      applySwaggerToken(token);
      setLocksAuthenticated(true);
      closeModal();
    } catch {
      errorEl.textContent = "Could not reach the server. Is the backend running?";
      errorEl.classList.add("visible");
    } finally {
      submitBtn.disabled = false;
    }
  }

  function togglePassword() {
    const input = document.getElementById("auth-password");
    input.type = input.type === "password" ? "text" : "password";
  }

  window.initCustomDocsAuth = function (ui) {
    swaggerUi = ui;
    restoreSession();

    const observer = new MutationObserver(() => injectLockIcons());
    const swaggerRoot = document.getElementById("swagger-ui");
    if (swaggerRoot) {
      observer.observe(swaggerRoot, { childList: true, subtree: true });
    }

    injectLockIcons();

    document.getElementById("auth-open-btn").addEventListener("click", openModal);
    document.getElementById("auth-modal-cancel").addEventListener("click", closeModal);
    document.getElementById("auth-modal-overlay").addEventListener("click", (e) => {
      if (e.target.id === "auth-modal-overlay") {
        closeModal();
      }
    });
    document.getElementById("auth-form").addEventListener("submit", handleAuthorize);
    document.getElementById("password-toggle").addEventListener("click", togglePassword);
  };
})();

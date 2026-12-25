document.addEventListener("DOMContentLoaded", () => {
  const tabLogin = document.getElementById("tabLogin");
  const tabRegister = document.getElementById("tabRegister");
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");
  const authAlert = document.getElementById("authAlert");

  function showAlert(msg, isError = true) {
    authAlert.textContent = msg;
    authAlert.className = `alert ${isError ? "alert-error" : "alert-success"}`;
  }

  function switchTab(mode) {
    authAlert.className = "alert hidden";
    if (mode === "register") {
      tabRegister.classList.add("active");
      tabLogin.classList.remove("active");
      registerForm.classList.remove("hidden");
      loginForm.classList.add("hidden");
    } else {
      tabLogin.classList.add("active");
      tabRegister.classList.remove("active");
      loginForm.classList.remove("hidden");
      registerForm.classList.add("hidden");
    }
  }

  const params = new URLSearchParams(window.location.search);
  if (params.get("mode") === "register") {
    switchTab("register");
  }

  tabLogin.addEventListener("click", () => switchTab("login"));
  tabRegister.addEventListener("click", () => switchTab("register"));

  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;

    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await res.json();
      if (!res.ok) {
        showAlert(data.error || "Login failed.");
        return;
      }
      window.location.href = "/dashboard";
    } catch {
      showAlert("Network error. Please try again.");
    }
  });

  registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const full_name = document.getElementById("regName").value.trim();
    const email = document.getElementById("regEmail").value.trim();
    const age_group = document.getElementById("regAgeGroup").value;
    const password = document.getElementById("regPassword").value;

    try {
      const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ full_name, email, age_group, password }),
      });
      const data = await res.json();
      if (!res.ok) {
        showAlert(data.error || "Registration failed.");
        return;
      }
      window.location.href = "/dashboard";
    } catch {
      showAlert("Network error. Please try again.");
    }
  });
});

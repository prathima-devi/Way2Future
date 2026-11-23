/* ==================================
   WAY 2 FUTURE - MAIN JAVASCRIPT
   Authentication (API) + Home page
   ================================== */

const HISTORY_KEY = "w2f_search_history";

function getHistory() {
  try {
    return JSON.parse(localStorage.getItem(HISTORY_KEY) || "{}");
  } catch (error) {
    return {};
  }
}

function saveHistory(all) {
  localStorage.setItem(HISTORY_KEY, JSON.stringify(all));
}

/* ---------------- Login / Signup tabs ---------------- */
function showForm(type) {
  const signup = document.getElementById("signupForm");
  const login = document.getElementById("loginForm");
  if (!signup || !login) return;

  signup.classList.toggle("hidden", type !== "signup");
  login.classList.toggle("hidden", type !== "login");
  document.getElementById("showSignup").classList.toggle("active", type === "signup");
  document.getElementById("showLogin").classList.toggle("active", type === "login");
  document.getElementById("authMessage").textContent = "";
}

function authMessage(text, isError) {
  const element = document.getElementById("authMessage");
  if (!element) return;
  element.textContent = text;
  element.className = "message" + (isError ? " error-text" : " success-text");
}

/* ---------------- Page navigation (home page sections) ---------------- */
function showPage(pageName) {
  document.querySelectorAll(".page").forEach(page => page.classList.remove("active-page"));
  const selected = document.getElementById(pageName + "Page");
  if (selected) selected.classList.add("active-page");

  document.querySelectorAll(".nav-btn[data-section]").forEach(button => {
    button.classList.toggle("active", button.dataset.section === pageName);
  });

  if (pageName === "profile") loadProfile();
  if (pageName === "history") loadHistory();
}

/* ---------------- Profile ---------------- */
function loadProfile() {
  const user = Session.user;
  if (!user) {
    window.location.href = "index.html";
    return;
  }
  const set = (id, value) => {
    const element = document.getElementById(id);
    if (element) element.textContent = value;
  };
  set("profileId", "W2F-" + String(user.id).padStart(4, "0"));
  set("profileName", user.username);
  set("profileEmail", user.email);
  set("profileRole", user.profile_role || (user.role === "admin" ? "Administrator" : user.role));
  set("profileField", user.career_field || "Not set");

  const values = {
    editUsername: user.username,
    editEmail: user.email,
    editRole: user.profile_role || (user.role === "admin" ? "Administrator" : user.role),
    editField: user.career_field || "",
    editPassword: ""
  };
  Object.entries(values).forEach(([id, value]) => {
    const input = document.getElementById(id);
    if (input) input.value = value || "";
  });

  const form = document.getElementById("profileUpdateForm");
  if (form && !form.dataset.wired) {
    form.dataset.wired = "true";
    form.addEventListener("submit", async event => {
      event.preventDefault();
      const message = document.getElementById("profileUpdateMessage");
      const button = form.querySelector("button[type='submit']");
      const payload = {
        username: document.getElementById("editUsername").value.trim(),
        email: document.getElementById("editEmail").value.trim(),
        profile_role: document.getElementById("editRole").value.trim(),
        career_field: document.getElementById("editField").value.trim(),
        password: document.getElementById("editPassword").value
      };
      try {
        if (message) message.classList.add("hidden");
        if (button) button.disabled = true;
        const updated = await api.post("/api/auth/profile", payload);
        Session.user = updated;
        document.getElementById("editPassword").value = "";
        loadProfile();
        if (message) {
          message.textContent = "Your profile has been updated.";
          message.className = "message success-text";
        }
        notify("Profile updated successfully.", "success");
      } catch (error) {
        if (message) {
          message.textContent = error.message;
          message.className = "message error-text";
        }
        notify(error.message, "error");
      } finally {
        if (button) button.disabled = false;
      }
    });
  }
}

/* ---------------- Search history (stored locally per account) ---------------- */
function loadHistory() {
  const user = Session.user;
  const list = document.getElementById("historyList");
  if (!user || !list) return;

  const entries = getHistory()[user.id] || [];
  list.innerHTML = "";
  if (!entries.length) {
    list.innerHTML = "<li>No search history available.</li>";
    return;
  }
  entries.forEach(item => {
    const li = document.createElement("li");
    li.textContent = item.query + " — " + item.date;
    list.appendChild(li);
  });
}

function clearHistory() {
  const user = Session.user;
  if (!user) return;
  const all = getHistory();
  all[user.id] = [];
  saveHistory(all);
  loadHistory();
  notify("Search history cleared.");
}

/* ---------------- Feature cards ---------------- */
function openFeature(feature) {
  const details = document.getElementById("featureDetails");
  const title = document.getElementById("featureTitle");
  const description = document.getElementById("featureDescription");
  if (!details || !title || !description) return;

  const descriptions = {
    "Latest Trends": "Explore new technologies, in-demand skills and changing career opportunities.",
    "Resume Building": "Learn how to prepare a clear and professional resume for job applications.",
    "Interview Preparation": "Practise common interview questions and improve your communication skills.",
    "Career Guides for Students": "Explore career paths, courses and skills that can help you plan your future.",
    "Shared Interview Experiences": "Read and learn from interview experiences shared by other candidates."
  };

  title.textContent = feature;
  description.textContent = descriptions[feature] || "Explore this section.";
  details.classList.remove("hidden");
  details.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

/* ---------------- Startup ---------------- */
document.addEventListener("DOMContentLoaded", async () => {
  const page = window.location.pathname.split("/").pop() || "index.html";

  /* ---------- Authentication page ---------- */
  if (page === "index.html" || page === "") {
    const existing = await Session.load();
    if (existing) {
      window.location.href = "home.html";
      return;
    }

    const signupForm = document.getElementById("signupForm");
    if (signupForm) {
      signupForm.addEventListener("submit", async event => {
        event.preventDefault();
        const body = {
          username: document.getElementById("createUsername").value.trim(),
          email: document.getElementById("createEmail").value.trim(),
          password: document.getElementById("createPassword").value,
          career_field: document.getElementById("createField").value.trim(),
          profile_role: document.getElementById("createRole").value.trim()
        };
        try {
          authMessage("Creating account...", false);
          const user = await api.post("/api/auth/signup", body);
          Session.user = user;
          Session.loaded = true;
          window.location.href = "home.html";
        } catch (error) {
          authMessage(error.message, true);
        }
      });
    }

    const loginForm = document.getElementById("loginForm");
    if (loginForm) {
      loginForm.addEventListener("submit", async event => {
        event.preventDefault();
        const body = {
          identity: document.getElementById("loginIdentity").value.trim(),
          password: document.getElementById("loginPassword").value
        };
        try {
          authMessage("Signing in...", false);
          const user = await api.post("/api/auth/login", body);
          Session.user = user;
          Session.loaded = true;
          window.location.href = user.role === "admin" ? "admin.html" : "home.html";
        } catch (error) {
          authMessage(error.message, true);
        }
      });
    }
    return;
  }

  /* ---------- Protected pages ---------- */
  const user = await Session.require();
  if (!user) return;

  if (page === "home.html") {
    renderAppShell("home");
    loadProfile();
    loadHistory();

    if (window.location.hash === "#profile") showPage("profile");
    if (window.location.hash === "#history") showPage("history");

    const searchForm = document.getElementById("searchForm");
    if (searchForm) {
      searchForm.addEventListener("submit", event => {
        event.preventDefault();
        const query = document.getElementById("careerSearch").value.trim();
        if (!query) return;

        const all = getHistory();
        const entries = all[user.id] || [];
        entries.unshift({ query, date: new Date().toLocaleString() });
        all[user.id] = entries.slice(0, 30);
        saveHistory(all);

        document.getElementById("searchText").textContent = "You searched for: " + query;
        document.getElementById("searchResult").classList.remove("hidden");
        document.getElementById("careerSearch").value = "";
      });
    }

  }
});

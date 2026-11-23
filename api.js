/* ==================================
   WAY 2 FUTURE - SHARED FRONT-END API
   ================================== */

const api = {
  async request(path, options = {}) {
    const settings = { method: options.method || "GET", headers: {} };

    if (options.form) {
      settings.body = options.form;
    } else if (options.body !== undefined) {
      settings.headers["Content-Type"] = "application/json";
      settings.body = JSON.stringify(options.body);
    }

    let response;
    try {
      response = await fetch(path, settings);
    } catch (error) {
      throw new Error("Cannot reach the server. Make sure server.py is running.");
    }

    let result;
    try {
      result = await response.json();
    } catch (error) {
      throw new Error("The server returned an unexpected response.");
    }

    if (!response.ok || !result.ok) {
      const error = new Error(result.error || "Request failed.");
      error.status = response.status;
      throw error;
    }
    return result.data;
  },

  get(path) {
    return this.request(path);
  },

  post(path, body) {
    return this.request(path, { method: "POST", body });
  },

  del(path) {
    return this.request(path, { method: "DELETE" });
  },

  upload(path, formData) {
    return this.request(path, { method: "POST", form: formData });
  }
};

/* ---------------- Session ---------------- */
const Session = {
  user: null,
  loaded: false,

  async load() {
    if (this.loaded) return this.user;
    try {
      this.user = await api.get("/api/auth/me");
    } catch (error) {
      this.user = null;
    }
    this.loaded = true;
    return this.user;
  },

  async require(role) {
    const user = await this.load();
    if (!user) {
      window.location.href = "index.html";
      return null;
    }
    if (role && user.role !== role) {
      window.location.href = "home.html";
      return null;
    }
    return user;
  },

  async logout() {
    try {
      await api.post("/api/auth/logout", {});
    } catch (error) {
      /* still redirect */
    }
    window.location.href = "index.html";
  }
};

/* ---------------- Shared HTML shell ---------------- */
const NAV_ITEMS = [
  { id: "home", label: "Home", icon: "⌂", href: "home.html", role: "user" },
  { id: "history", label: "Search History", icon: "◷", href: "home.html#history", role: "user" },
  { id: "interview", label: "Interview Prep", icon: "🎤", href: "interviewpreparation.html", role: "user" },
  { id: "career", label: "Career Path", icon: "🧭", href: "careerpath.html", role: "user" },
  { id: "companies", label: "Companies", icon: "🏢", href: "companies.html", role: "user" },
  { id: "doubts", label: "Ask Admin", icon: "💬", href: "doubts.html", role: "user" },
  { id: "admin", label: "Admin Panel", icon: "⚙", href: "admin.html", role: "admin" }
];

function renderAppShell(activeId) {
  const holder = document.getElementById("appSidebar");
  if (!holder) return;

  const user = Session.user;
  const items = NAV_ITEMS.filter(item => item.role === "user" || (user && user.role === item.role));

  holder.innerHTML = `
    <div class="profile-shortcut" onclick="window.location.href='home.html#profile'">
      <span>👤</span> ${escapeHtml(user ? user.username : "My Profile")}
    </div>

    <div class="brand-logo sidebar-logo">
      <svg viewBox="0 0 320 110" class="rocket-cloud-logo" aria-hidden="true">
        <path d="M20 76 Q100 5 180 65" class="flight-path"/>
        <g class="paper-rocket">
          <path d="M35 60 L105 15 L82 78 L65 57 Z" fill="#fff" stroke="#1456a8" stroke-width="3"/>
          <path d="M35 60 L105 15 L65 57 Z" fill="#dceeff" stroke="#1456a8" stroke-width="2"/>
          <path d="M65 57 L82 78 L105 15 Z" fill="#f05b5b" stroke="#1456a8" stroke-width="2"/>
          <path d="M65 57 L55 82 L70 67" fill="#2688e8" stroke="#1456a8" stroke-width="2"/>
        </g>
        <path d="M220 76 C198 76 193 52 211 43 C214 19 250 15 262 38
                 C282 30 300 46 295 65 C292 75 283 79 270 79 Z"
              fill="#fff" stroke="#65aef0" stroke-width="4"/>
      </svg>
      <h2>WAY 2 FUTURE</h2>
    </div>

    <nav class="sidebar-nav">
      ${items.map(item => `
        <button class="nav-btn ${item.id === activeId ? "active" : ""}"
                onclick="window.location.href='${item.href}'">
          ${item.icon} ${item.label}
        </button>`).join("")}
    </nav>

    <button class="logout-btn" onclick="Session.logout()">⇥ Sign Out</button>
  `;
}

/* ---------------- Utilities ---------------- */
function escapeHtml(value) {
  return String(value === undefined || value === null ? "" : value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value.replace(" ", "T"));
  return isNaN(date.getTime()) ? value : date.toLocaleDateString(undefined, {
    year: "numeric", month: "short", day: "numeric"
  });
}

function notify(message, type = "info") {
  let box = document.getElementById("globalToast");
  if (!box) {
    box = document.createElement("div");
    box.id = "globalToast";
    box.className = "global-toast";
    document.body.appendChild(box);
  }
  box.textContent = message;
  box.className = "global-toast visible " + type;
  clearTimeout(box._timer);
  box._timer = setTimeout(() => {
    box.className = "global-toast";
  }, 4000);
}

function emptyState(message) {
  return `<div class="empty-state">${escapeHtml(message)}</div>`;
}

function showPageError(error) {
  notify(error.message || "Something went wrong.", "error");
}

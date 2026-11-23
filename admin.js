/* ==================================
   WAY 2 FUTURE - ADMIN PANEL LOGIC
   ================================== */
let adminCompanies = [];

function switchTab(name) {
  document.querySelectorAll(".admin-tab").forEach(button => {
    button.classList.toggle("active", button.dataset.tab === name);
  });
  document.querySelectorAll(".admin-tab-panel").forEach(panel => {
    panel.classList.toggle("active-panel", panel.id === "tab-" + name);
  });
}

function adminRow(title, subtitle, meta, deletePath) {
  return `
    <div class="admin-row">
      <div class="admin-row-main">
        <strong>${escapeHtml(title)}</strong>
        ${subtitle ? `<p>${escapeHtml(subtitle)}</p>` : ""}
      </div>
      <div class="admin-row-meta">${meta || ""}</div>
      <button class="delete-btn" onclick="deleteItem('${deletePath}', this)" title="Delete">🗑 Delete</button>
    </div>`;
}

async function deleteItem(path, button) {
  if (!confirm("Delete this item? This cannot be undone.")) return;
  try {
    await api.del(path);
    button.closest(".admin-row").remove();
    // Refresh the affected list so its empty state reappears after the
    // final item is deleted.
    const resource = path.split("/")[3];
    const reloaders = {
      notes: loadNotes, questions: loadQuestions, companies: loadCompanies,
      jobs: loadJobs, paths: loadPaths, doubts: loadDoubts
    };
    if (reloaders[resource]) reloaders[resource]();
    await loadDashboard();
    notify("Item deleted.");
  } catch (error) {
    notify(error.message, "error");
  }
}

async function loadDashboard() {
  try {
    const data = await api.get("/api/dashboard");
    const cards = [
      ["📕", "PDF Notes", data.notes],
      ["❓", "Questions", data.questions],
      ["🏢", "Companies", data.companies],
      ["💼", "Vacancies", data.jobs],
      ["🧭", "Career Paths", data.paths],
      ["💬", "Pending Doubts", data.pending_doubts]
    ];
    document.getElementById("dashboardCards").innerHTML = cards.map(([icon, label, value]) => `
      <div class="content-card stat-card">
        <span class="stat-icon">${icon}</span>
        <strong>${value}</strong>
        <span>${label}</span>
      </div>`).join("");
  } catch (error) {
    showPageError(error);
  }
}

async function loadNotes() {
  try {
    const notes = await api.get("/api/notes");
    document.getElementById("adminNotes").innerHTML = notes.length
      ? notes.map(note => adminRow(
          note.title,
          note.description,
          `<a href="/api/notes/${note.id}/file" target="_blank" rel="noopener noreferrer">View PDF ↗</a><br><span class="muted small">${formatDate(note.created_at)}</span>`,
          `/api/admin/notes/${note.id}`
        )).join("")
      : emptyState("No notes uploaded yet.");
  } catch (error) {
    showPageError(error);
  }
}

async function loadQuestions() {
  try {
    const questions = await api.get("/api/questions");
    document.getElementById("adminQuestions").innerHTML = questions.length
      ? questions.map(item => adminRow(
          item.question,
          item.answer,
          `<span class="path-badge">${escapeHtml(item.company)}</span> <span class="muted small">${escapeHtml(item.category)}</span>`,
          `/api/admin/questions/${item.id}`
        )).join("")
      : emptyState("No questions added yet.");
  } catch (error) {
    showPageError(error);
  }
}

async function loadCompanies() {
  try {
    adminCompanies = await api.get("/api/companies");
    document.getElementById("adminCompanies").innerHTML = adminCompanies.length
      ? adminCompanies.map(company => adminRow(
          company.name,
          company.description,
          `${company.jobs.length} vacancies · ${escapeHtml(company.industry || "General")}`,
          `/api/admin/companies/${company.id}`
        )).join("")
      : emptyState("No companies added yet.");

    // One shared suggestion list for the question and vacancy company fields.
    // Both fields are free text, so the admin can type a brand-new company.
    const options = adminCompanies.map(c => `<option value="${escapeHtml(c.name)}"></option>`).join("");
    document.getElementById("companyNames").innerHTML = options;
  } catch (error) {
    showPageError(error);
  }
}

async function loadJobs() {
  try {
    const companies = await api.get("/api/companies");
    const jobs = [];
    companies.forEach(company => {
      company.jobs.forEach(job => jobs.push({ ...job, companyName: company.name }));
    });
    document.getElementById("adminJobs").innerHTML = jobs.length
      ? jobs.map(job => adminRow(
          job.title,
          job.requirements,
          `<span class="path-badge">${escapeHtml(job.companyName)}</span><br><span class="muted small">${formatDate(job.posted_on)}</span>`,
          `/api/admin/jobs/${job.id}`
        )).join("")
      : emptyState("No vacancies posted yet.");
  } catch (error) {
    showPageError(error);
  }
}

async function loadPaths() {
  try {
    const paths = await api.get("/api/paths");
    document.getElementById("adminPaths").innerHTML = paths.length
      ? paths.map(path => adminRow(
          path.title,
          path.description,
          `<span class="path-badge">${escapeHtml(path.level || path.field)}</span><br>` +
          `<span class="muted small">Study: ${escapeHtml(path.field)} · ${(path.steps || []).length} steps</span>` +
          (path.aliases ? `<br><span class="muted small">Also matches: ${escapeHtml(path.aliases)}</span>` : ""),
          `/api/admin/paths/${path.id}`
        )).join("")
      : emptyState("No career paths added yet.");
  } catch (error) {
    showPageError(error);
  }
}

async function loadDoubts() {
  try {
    const doubts = await api.get("/api/admin/doubts");
    const holder = document.getElementById("adminDoubts");
    holder.innerHTML = doubts.length
      ? doubts.map(doubt => {
          const answered = doubt.status === "replied" && doubt.admin_reply;
          return `
          <div class="admin-row doubt-admin-row">
            <div class="admin-row-main">
              <strong>${escapeHtml(doubt.question)}</strong>
              <p class="muted small">
                Asked by ${escapeHtml(doubt.user_name || "User")}${doubt.user_email ? " · " + escapeHtml(doubt.user_email) : ""}
                · ${formatDate(doubt.created_at)}
              </p>
              <span class="path-badge ${answered ? "doubt-badge-replied" : "doubt-badge-pending"}">
                ${answered ? "Answered" : "Awaiting reply"}
              </span>
              ${answered ? `
                <div class="doubt-reply">
                  <strong>Your reply${doubt.replied_by_name ? " · " + escapeHtml(doubt.replied_by_name) : ""}</strong>
                  <p>${escapeHtml(doubt.admin_reply)}</p>
                  <span class="muted small">${formatDate(doubt.replied_at)}</span>
                </div>` : ""}
            </div>
            <div class="doubt-admin-actions">
              <textarea id="doubtReply${doubt.id}" rows="3" maxlength="5000"
                        placeholder="Write your reply to this question...">${answered ? escapeHtml(doubt.admin_reply) : ""}</textarea>
              <button class="primary-btn small-btn" onclick="replyDoubt(${doubt.id}, this)">
                ${answered ? "Update reply" : "Send reply"}
              </button>
              <button class="delete-btn" onclick="deleteItem('/api/admin/doubts/${doubt.id}', this)" title="Delete">🗑 Delete</button>
            </div>
          </div>`;
        }).join("")
      : emptyState("No questions from users yet. When someone asks a doubt, it will appear here.");
  } catch (error) {
    showPageError(error);
  }
}

async function replyDoubt(id, button) {
  const textarea = document.getElementById("doubtReply" + id);
  const reply = textarea ? textarea.value.trim() : "";
  if (!reply) {
    notify("Please type a reply first.", "error");
    return;
  }
  button.disabled = true;
  try {
    await api.post("/api/admin/doubts/" + id + "/reply", { reply });
    notify("Reply sent. The user can now see it under Ask Admin.", "success");
    loadDoubts();
    loadDashboard();
  } catch (error) {
    notify(error.message, "error");
  } finally {
    button.disabled = false;
  }
}

function refreshAll() {
  loadDashboard();
  loadNotes();
  loadQuestions();
  loadCompanies();
  loadJobs();
  loadPaths();
  loadDoubts();
}

document.addEventListener("DOMContentLoaded", async () => {
  const user = await Session.require("admin");
  if (!user) return;
  renderAppShell("admin");
  document.getElementById("adminWelcome").textContent = "Signed in as " + user.username;
  refreshAll();

  /* Upload PDF notes */
  document.getElementById("noteForm").addEventListener("submit", async event => {
    event.preventDefault();
    const form = new FormData();
    form.append("title", document.getElementById("noteTitle").value.trim());
    form.append("description", document.getElementById("noteDescription").value.trim());
    form.append("file", document.getElementById("noteFile").files[0]);
    try {
      await api.upload("/api/admin/notes", form);
      event.target.reset();
      notify("PDF notes uploaded successfully.", "success");
      loadNotes();
      loadDashboard();
    } catch (error) {
      notify(error.message, "error");
    }
  });

  /* Add question */
  document.getElementById("questionForm").addEventListener("submit", async event => {
    event.preventDefault();
    try {
      await api.post("/api/admin/questions", {
        company: document.getElementById("qCompany").value.trim(),
        category: document.getElementById("qCategory").value.trim(),
        question: document.getElementById("qText").value.trim(),
        answer: document.getElementById("qAnswer").value.trim(),
        difficulty: document.getElementById("qDifficulty").value.trim()
      });
      event.target.reset();
      notify("Question added.", "success");
      loadQuestions();
      loadCompanies();
      loadDashboard();
    } catch (error) {
      notify(error.message, "error");
    }
  });

  /* Add company */
  document.getElementById("companyForm").addEventListener("submit", async event => {
    event.preventDefault();
    try {
      await api.post("/api/admin/companies", {
        name: document.getElementById("cName").value,
        industry: document.getElementById("cIndustry").value,
        description: document.getElementById("cDescription").value,
        location: document.getElementById("cLocation").value,
        website: document.getElementById("cWebsite").value
      });
      event.target.reset();
      notify("Company added.", "success");
      loadCompanies();
      loadJobs();
      loadDashboard();
    } catch (error) {
      notify(error.message, "error");
    }
  });

  /* Add vacancy */
  document.getElementById("jobForm").addEventListener("submit", async event => {
    event.preventDefault();
    try {
      await api.post("/api/admin/jobs", {
        company: document.getElementById("jCompany").value.trim(),
        title: document.getElementById("jTitle").value.trim(),
        location: document.getElementById("jLocation").value.trim(),
        job_type: document.getElementById("jType").value.trim(),
        experience: document.getElementById("jExperience").value.trim(),
        salary: document.getElementById("jSalary").value.trim(),
        description: document.getElementById("jDescription").value.trim(),
        requirements: document.getElementById("jRequirements").value.trim()
      });
      event.target.reset();
      notify("Vacancy posted.", "success");
      loadCompanies();
      loadJobs();
      loadDashboard();
    } catch (error) {
      notify(error.message, "error");
    }
  });

  /* Add career path */
  document.getElementById("pathAdminForm").addEventListener("submit", async event => {
    event.preventDefault();
    try {
      await api.post("/api/admin/paths", {
        field: document.getElementById("pField").value,
        level: document.getElementById("pLevel").value,
        aliases: document.getElementById("pAliases").value,
        role: document.getElementById("pRole").value,
        title: document.getElementById("pTitle").value,
        description: document.getElementById("pDescription").value,
        steps: document.getElementById("pSteps").value
      });
      event.target.reset();
      notify("Career path added.", "success");
      loadPaths();
      loadDashboard();
    } catch (error) {
      notify(error.message, "error");
    }
  });
});

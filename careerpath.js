/* Career Path Finder - answer two questions, then show admin-managed future paths */

function stepText(step) {
  if (typeof step === "string") return step;
  return [step && step.title, step && step.detail].filter(Boolean).join(" — ");
}

function pathCard(path, openDetails, compact) {
  const steps = (path.steps || []).map((step, index) => `
    <li class="path-step">
      <span class="step-number">${index + 1}</span>
      <div>${escapeHtml(stepText(step))}</div>
    </li>`).join("");

  const badge = path.source === "generated" ? "General guide" : (path.level || path.field);
  const count = (path.steps || []).length;
  const meta = [];
  if (path.source !== "generated" && path.field) {
    meta.push(`Interest / course: ${escapeHtml(path.field)}`);
  }
  if (path.role) meta.push(`Role: ${escapeHtml(path.role)}`);

  return `
    <article class="content-card path-card${compact ? " compact" : ""}">
      <span class="path-badge">${escapeHtml(badge)}</span>
      <h3>${escapeHtml(path.title || path.field)}</h3>
      ${meta.length ? `<p class="path-meta">${meta.join(" · ")}</p>` : ""}
      ${compact ? "" : (path.description ? `<p>${escapeHtml(path.description)}</p>` : "")}
      ${count ? `
        <details class="path-steps-toggle"${openDetails ? " open" : ""}>
          <summary>${openDetails ? "Hide" : "Show"} ${count} step${count === 1 ? "" : "s"}</summary>
          <ol class="path-steps">${steps}</ol>
        </details>` : "<p class='muted small'>No steps added yet.</p>"}
    </article>`;
}

function companyMiniCard(company) {
  const roles = (company.jobs || []).map(job => job.title).filter(Boolean);
  return `
    <article class="company-mini-card">
      <h3>${escapeHtml(company.name)}</h3>
      ${company.industry ? `<span class="path-badge">${escapeHtml(company.industry)}</span>` : ""}
      ${roles.length
        ? `<p class="muted small"><strong>Open roles:</strong> ${roles.map(escapeHtml).join(", ")}</p>`
        : `<p class="muted small">No current vacancy listed</p>`}
      <a class="text-link" href="companies.html">View roles &amp; requirements →</a>
    </article>`;
}

document.addEventListener("DOMContentLoaded", async () => {
  const user = await Session.require();
  if (!user) return;
  renderAppShell("career");

  const roleInput = document.getElementById("roleInput");
  const fieldInput = document.getElementById("fieldInput");

  async function loadAll() {
    const holder = document.getElementById("allPaths");
    try {
      const paths = await api.get("/api/paths");
      document.getElementById("browseCount").textContent = paths.length + " paths";
      holder.innerHTML = paths.length
        ? paths.map(path => pathCard(path, false, true)).join("")
        : emptyState("No career paths have been added yet.");
    } catch (error) {
      holder.innerHTML = emptyState(error.message);
    }
  }

  document.getElementById("pathForm").addEventListener("submit", async event => {
    event.preventDefault();
    const role = roleInput.value.trim();
    const interest = fieldInput.value.trim();
    if (!role || !interest) {
      notify("Please answer both questions to see your future paths.", "error");
      return;
    }

    const result = document.getElementById("pathResult");
    const cards = document.getElementById("pathCards");
    result.classList.remove("hidden");
    document.getElementById("pathResultTitle").textContent = "Finding your next steps...";
    cards.innerHTML = "<p class='muted'>Matching your role and skills with the paths your admin added...</p>";

    try {
      const data = await api.post("/api/roles/guide", { role, interest, field: interest });
      document.getElementById("pathResultTitle").textContent =
        data.headline || "Future paths for " + (data.interest || data.study || interest || role);
      cards.innerHTML = data.paths.length
        ? data.paths.map(path => pathCard(path, false, false)).join("")
        : emptyState("No paths match yet. Ask your administrator to add one.");

      document.getElementById("companyGuideNote").textContent = data.companies.length
        ? "Open a company to see current vacancies and the exact requirements for each role."
        : "No companies have been added yet. Ask your administrator to add companies and vacancies.";
      document.getElementById("companyGuideCards").innerHTML = data.companies.length
        ? data.companies.map(companyMiniCard).join("")
        : emptyState("No companies have been added yet.");
      document.getElementById("companyGuide").classList.remove("hidden");

      result.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (error) {
      cards.innerHTML = emptyState(error.message);
      notify(error.message, "error");
    }
  });

  document.querySelectorAll(".cp-chips button").forEach(button => {
    button.addEventListener("click", () => {
      fieldInput.value = button.dataset.field;
      if (!roleInput.value.trim()) roleInput.value = "Student";
      document.getElementById("pathForm").requestSubmit();
    });
  });

  loadAll();
});

/* Companies & vacancies - user phase */
let allCompanies = [];

function jobCard(job) {
  return `
    <article class="content-card job-card">
      <div class="job-head">
        <h3>${escapeHtml(job.title)}</h3>
        <span class="job-type">${escapeHtml(job.job_type || "Job")}</span>
      </div>
      <div class="job-meta">
        ${job.location ? `<span>📍 ${escapeHtml(job.location)}</span>` : ""}
        ${job.experience ? `<span>🕒 ${escapeHtml(job.experience)}</span>` : ""}
        ${job.salary ? `<span>💰 ${escapeHtml(job.salary)}</span>` : ""}
      </div>
      ${job.description ? `<p>${escapeHtml(job.description)}</p>` : ""}
      <div class="requirements">
        <h4>Requirements to apply</h4>
        <p>${escapeHtml(job.requirements)}</p>
      </div>
      <p class="muted small">Posted ${formatDate(job.posted_on)}</p>
    </article>`;
}

function companyCard(company) {
  const count = company.jobs.length;
  return `
    <article class="content-card company-card" onclick="openCompany(${company.id})">
      <div class="company-avatar">${escapeHtml(company.name.charAt(0).toUpperCase())}</div>
      <h3>${escapeHtml(company.name)}</h3>
      ${company.industry ? `<span class="path-badge">${escapeHtml(company.industry)}</span>` : ""}
      <p>${escapeHtml(company.description || "No description added.")}</p>
      <div class="company-card-footer">
        ${company.location ? `<span>📍 ${escapeHtml(company.location)}</span>` : ""}
        <strong class="${count ? "hiring-badge" : ""}">${count ? "🟢 Hiring: " : ""}${count} open ${count === 1 ? "role" : "roles"}</strong>
      </div>
      <button type="button" class="primary-btn company-view-btn" onclick="openCompany(${company.id})">
        View roles &amp; requirements →
      </button>
    </article>`;
}

function showCompanyList() {
  document.getElementById("companyListView").classList.remove("hidden");
  document.getElementById("companyDetailView").classList.add("hidden");
}

function openCompany(id) {
  const company = allCompanies.find(item => item.id === id);
  if (!company) return;

  const detail = document.getElementById("companyDetail");
  detail.innerHTML = `
    <div class="content-card company-hero">
      <div class="company-avatar large">${escapeHtml(company.name.charAt(0).toUpperCase())}</div>
      <div>
        <h1>${escapeHtml(company.name)}</h1>
        ${company.industry ? `<p class="muted">${escapeHtml(company.industry)}</p>` : ""}
        <p>${escapeHtml(company.description || "")}</p>
        <div class="company-card-footer">
          ${company.location ? `<span>📍 ${escapeHtml(company.location)}</span>` : ""}
          ${company.website ? `<a href="${escapeHtml(company.website)}" target="_blank" rel="noopener noreferrer">Visit website ↗</a>` : ""}
        </div>
      </div>
    </div>

    <h2>Open vacancies &amp; requirements</h2>
    <p class="muted">${company.jobs.length
      ? `${company.name} currently has ${company.jobs.length} open ${company.jobs.length === 1 ? "role" : "roles"}. Each role below lists what you need to apply.`
      : "No vacancies have been added for this company yet. Please check back after the administrator posts one."}</p>
    <div id="jobList">
      ${company.jobs.length ? company.jobs.map(jobCard).join("") : emptyState("No vacancies have been added for this company yet.")}
    </div>`;

  document.getElementById("companyListView").classList.add("hidden");
  document.getElementById("companyDetailView").classList.remove("hidden");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function renderCompanies() {
  const query = document.getElementById("companySearch").value.trim().toLowerCase();
  const filtered = allCompanies.filter(company => {
    const text = (company.name + " " + (company.industry || "") + " " +
      company.jobs.map(job => job.title).join(" ")).toLowerCase();
    return text.includes(query);
  });

  const holder = document.getElementById("companyList");
  holder.innerHTML = filtered.length
    ? filtered.map(companyCard).join("")
    : emptyState("No companies match your search.");
}

document.addEventListener("DOMContentLoaded", async () => {
  const user = await Session.require();
  if (!user) return;
  renderAppShell("companies");

  document.getElementById("companySearch").addEventListener("input", renderCompanies);

  try {
    allCompanies = await api.get("/api/companies");
    renderCompanies();
  } catch (error) {
    document.getElementById("companyList").innerHTML = emptyState(error.message);
  }
});

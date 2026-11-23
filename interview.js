/* Interview preparation - user phase */
let allQuestions = [];

const CATEGORY_LABELS = {
  hr: "Introduction & HR",
  behavioral: "Behavioural",
  technical: "Technical",
  closing: "Situational & closing",
  other: "Other"
};

function renderNotes(notes) {
  const holder = document.getElementById("notesList");
  if (!notes.length) {
    holder.innerHTML = emptyState("No notes uploaded yet. Please check back after your administrator adds them.");
    return;
  }
  holder.innerHTML = notes.map(note => `
    <article class="content-card note-card">
      <div class="note-icon">📕</div>
      <h3>${escapeHtml(note.title)}</h3>
      <p>${escapeHtml(note.description || "Interview key features and notes.")}</p>
      <p class="muted small">Added ${formatDate(note.created_at)}</p>
      <a class="primary-btn note-link" href="/api/notes/${note.id}/file" target="_blank" rel="noopener noreferrer">Open PDF ↗</a>
    </article>`).join("");
}

function renderQuestions() {
  const query = document.getElementById("questionSearch").value.trim().toLowerCase();
  const company = document.getElementById("questionCompany").value;
  const category = document.getElementById("questionCategory").value;

  const filtered = allQuestions.filter(item => {
    const text = (item.question + " " + (item.answer || "") + " " + item.company).toLowerCase();
    return (!query || text.includes(query)) &&
      (company === "all" || item.company === company) &&
      (category === "all" || item.category === category);
  });

  document.getElementById("questionCount").textContent =
    `${filtered.length} ${filtered.length === 1 ? "question" : "questions"}`;

  const holder = document.getElementById("questionList");
  if (!filtered.length) {
    holder.innerHTML = emptyState("No questions match your filters.");
    return;
  }

  holder.innerHTML = filtered.map(item => `
    <details class="question-item">
      <summary>
        <span class="question-company">${escapeHtml(item.company)}</span>
        <span class="question-text">${escapeHtml(item.question)}</span>
        ${item.difficulty ? `<span class="difficulty ${escapeHtml((item.difficulty || "").toLowerCase().replace(/\s+/g, "-"))}">${escapeHtml(item.difficulty)}</span>` : ""}
      </summary>
      <div class="question-answer">
        <strong>Answer / approach</strong>
        <p>${escapeHtml(item.answer || "No answer added by the administrator.")}</p>
        <span class="muted small">Category: ${escapeHtml(item.category)} · Added ${formatDate(item.created_at)}</span>
      </div>
    </details>`).join("");
}

document.addEventListener("DOMContentLoaded", async () => {
  const user = await Session.require();
  if (!user) return;
  renderAppShell("interview");

  try {
    const [notes, questions] = await Promise.all([
      api.get("/api/notes"),
      api.get("/api/questions")
    ]);
    renderNotes(notes);
    allQuestions = questions;

    const companies = [...new Set(questions.map(item => item.company))].sort();
    const select = document.getElementById("questionCompany");
    companies.forEach(name => {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      select.appendChild(option);
    });

    // Categories come from the admin's questions, so custom categories filter too.
    const categories = [...new Set(questions.map(item => item.category).filter(Boolean))].sort();
    const categorySelect = document.getElementById("questionCategory");
    categorySelect.innerHTML = '<option value="all">All categories</option>';
    categories.forEach(name => {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = CATEGORY_LABELS[name] || name;
      categorySelect.appendChild(option);
    });

    renderQuestions();
  } catch (error) {
    document.getElementById("notesList").innerHTML = emptyState(error.message);
    document.getElementById("questionList").innerHTML = emptyState(error.message);
  }

  ["questionSearch", "questionCompany", "questionCategory"].forEach(id => {
    document.getElementById(id).addEventListener("input", renderQuestions);
  });

});

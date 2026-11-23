/* ==================================
   WAY 2 FUTURE - ASK THE ADMIN
   Shared doubt composer used by the home, interview and Ask Admin pages.
   ================================== */

/* Any form marked data-doubt-form is handled here. The question must live in
   an element marked data-doubt-input; an optional data-doubt-note element gets
   a short confirmation message after the doubt is sent. */
document.addEventListener("submit", async event => {
  const form = event.target.closest("[data-doubt-form]");
  if (!form) return;
  event.preventDefault();

  const input = form.querySelector("[data-doubt-input]");
  const note = form.querySelector("[data-doubt-note]");
  const button = form.querySelector("button[type='submit']");
  const question = (input ? input.value : "").trim();

  if (!question) {
    notify("Please type your question first.", "error");
    if (input) input.focus();
    return;
  }

  if (button) button.disabled = true;
  try {
    await api.post("/api/doubts", { question });
    if (input) input.value = "";
    if (note) {
      note.textContent = "Sent. Your admin will reply — check Ask Admin for updates.";
      note.classList.remove("hidden");
    }
    notify("Your question was sent to the admin.", "success");
    if (typeof onDoubtSubmitted === "function") onDoubtSubmitted();
  } catch (error) {
    notify(error.message, "error");
  } finally {
    if (button) button.disabled = false;
  }
});

const API_BASE = "http://127.0.0.1:8000";

document.getElementById("form-inscricao")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const feedback = document.getElementById("form-feedback");
  const btn = document.getElementById("btn-submit");

  const nome = form.nome.value.trim();
  const email = form.email.value.trim();
  const instituicao = form.instituicao.value.trim();
  const mensagem = form.mensagem.value.trim();

  if (!nome || !email || !instituicao) {
    feedback.textContent = "Preencha nome, e-mail e instituição.";
    feedback.className = "form-feedback err";
    return;
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    feedback.textContent = "E-mail inválido.";
    feedback.className = "form-feedback err";
    return;
  }

  btn.disabled = true;
  btn.textContent = "Enviando…";
  feedback.textContent = "";
  feedback.className = "form-feedback";

  try {
    const res = await fetch(`${API_BASE}/api/inscricoes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nome, email, instituicao, mensagem }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Erro ${res.status}`);
    }
    feedback.textContent = "Inscrição enviada com sucesso! Entraremos em contato em breve.";
    feedback.className = "form-feedback ok";
    form.reset();
  } catch (err) {
    feedback.textContent =
      err.message === "Failed to fetch"
        ? "API indisponível. Inicie o servidor: cd api && uvicorn main:app --reload"
        : `Erro: ${err.message}`;
    feedback.className = "form-feedback err";
  } finally {
    btn.disabled = false;
    btn.textContent = "Enviar inscrição";
  }
});

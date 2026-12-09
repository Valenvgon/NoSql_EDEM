(() => {
  "use strict";

  const config = window.APP_CONFIG || {};
  const apiBaseUrl = typeof config.API_BASE_URL === "string"
    ? config.API_BASE_URL.replace(/\/$/, "")
    : "";
  const state = { editingId: null, loading: false };

  const form = document.querySelector("#message-form");
  const messageInput = document.querySelector("#message");
  const messageCount = document.querySelector("#message-count");
  const publishButton = document.querySelector("#publish-button");
  const formFeedback = document.querySelector("#form-feedback");
  const messagesFeedback = document.querySelector("#messages-feedback");
  const messagesList = document.querySelector("#messages-list");
  const categoryFilter = document.querySelector("#category-filter");
  const refreshButton = document.querySelector("#refresh-button");
  const statusElement = document.querySelector("#api-status");
  const editDialog = document.querySelector("#edit-dialog");
  const editForm = document.querySelector("#edit-form");
  const editFeedback = document.querySelector("#edit-feedback");
  const closeDialogButton = document.querySelector("#close-dialog");
  const cancelEditButton = document.querySelector("#cancel-edit");

  function setFeedback(element, message = "", isSuccess = false) {
    element.textContent = message;
    element.classList.toggle("success", Boolean(message) && isSuccess);
  }

  function setApiStatus(status, text) {
    statusElement.className = `api-status ${status}`;
    statusElement.lastElementChild.textContent = text;
  }

  function updateCharacterCount() {
    messageCount.textContent = `${messageInput.value.length}/300`;
  }

  function getFormPayload(formElement) {
    const data = new FormData(formElement);
    return {
      student_name: String(data.get("student_name") || "").trim(),
      message: String(data.get("message") || "").trim(),
      category: String(data.get("category") || ""),
      rating: Number(data.get("rating"))
    };
  }

  function validatePayload(payload) {
    if (!payload.student_name || !payload.message) {
      return "El nombre y el mensaje son obligatorios.";
    }
    if (payload.message.length > 300) {
      return "El mensaje no puede superar 300 caracteres.";
    }
    if (!Number.isInteger(payload.rating) || payload.rating < 1 || payload.rating > 5) {
      return "La valoración debe ser un número entero entre 1 y 5.";
    }
    return "";
  }

  async function apiRequest(path, options = {}) {
    if (!apiBaseUrl) {
      throw new Error("Falta frontend/config.js. Copia config.example.js y configura API_BASE_URL.");
    }

    const requestOptions = { ...options };
    requestOptions.headers = { Accept: "application/json", ...(options.headers || {}) };
    if (options.body) {
      requestOptions.headers["Content-Type"] = "application/json";
    }

    let response;
    try {
      response = await fetch(`${apiBaseUrl}${path}`, requestOptions);
    } catch (error) {
      throw new Error("No se pudo conectar con la API. Revisa la URL, Cloud Run y CORS.");
    }

    const rawBody = await response.text();
    let body = null;
    if (rawBody) {
      try {
        body = JSON.parse(rawBody);
      } catch (error) {
        body = null;
      }
    }

    if (!response.ok) {
      const details = body && body.error && body.error.details;
      const detailMessage = Array.isArray(details) && details[0] && details[0].message;
      const errorMessage = body && body.error && body.error.message;
      throw new Error(detailMessage || errorMessage || `La API ha respondido con HTTP ${response.status}.`);
    }
    return body;
  }

  function createTextElement(tagName, text, className = "") {
    const element = document.createElement(tagName);
    element.textContent = text;
    if (className) {
      element.className = className;
    }
    return element;
  }

  function formatDate(isoDate) {
    if (!isoDate) {
      return "Pendiente de confirmar";
    }
    const date = new Date(isoDate);
    if (Number.isNaN(date.getTime())) {
      return isoDate;
    }
    return new Intl.DateTimeFormat("es-ES", {
      dateStyle: "medium",
      timeStyle: "short"
    }).format(date);
  }

  function renderMessage(message) {
    const card = document.createElement("article");
    card.className = "message-card";

    const header = document.createElement("div");
    header.className = "message-card__header";
    header.append(
      createTextElement("h3", message.student_name, "student-name"),
      createTextElement("span", `★ ${message.rating}/5`, "rating")
    );

    const category = createTextElement("span", message.category, "tag");
    const text = createTextElement("p", message.message, "message-text");

    const footer = document.createElement("footer");
    footer.className = "message-card__footer";
    const metadata = document.createElement("div");
    metadata.className = "metadata";
    metadata.append(
      createTextElement("span", `Creado: ${formatDate(message.created_at)}`),
      createTextElement("span", `ID: ${message.id}`)
    );

    const actions = document.createElement("div");
    actions.className = "card-actions";
    const editButton = createTextElement("button", "Editar", "button secondary small");
    editButton.type = "button";
    editButton.addEventListener("click", () => openEditDialog(message));
    const deleteButton = createTextElement("button", "Eliminar", "button danger small");
    deleteButton.type = "button";
    deleteButton.addEventListener("click", () => deleteMessage(message.id));
    actions.append(editButton, deleteButton);
    footer.append(metadata, actions);
    card.append(header, category, text, footer);
    return card;
  }

  function renderMessages(messages) {
    messagesList.replaceChildren();
    if (!messages.length) {
      messagesList.append(createTextElement("p", "Todavía no hay mensajes para este filtro. Publica el primero.", "empty-state"));
      return;
    }
    messages.forEach((message) => messagesList.append(renderMessage(message)));
  }

  async function loadMessages() {
    if (state.loading) return;
    state.loading = true;
    refreshButton.disabled = true;
    messagesList.replaceChildren(createTextElement("p", "Cargando mensajes…", "loading"));
    setFeedback(messagesFeedback);
    const category = categoryFilter.value;
    const query = new URLSearchParams({ limit: "50" });
    if (category) query.set("category", category);

    try {
      const data = await apiRequest(`/messages?${query.toString()}`);
      renderMessages(data.messages || []);
    } catch (error) {
      messagesList.replaceChildren();
      setFeedback(messagesFeedback, error.message);
    } finally {
      state.loading = false;
      refreshButton.disabled = false;
    }
  }

  async function checkHealth() {
    if (!apiBaseUrl) {
      setApiStatus("offline", "Configura config.js");
      return false;
    }
    try {
      await apiRequest("/health");
      setApiStatus("online", "API disponible");
      return true;
    } catch (error) {
      setApiStatus("offline", "API no disponible");
      setFeedback(messagesFeedback, error.message);
      return false;
    }
  }

  async function publishMessage(event) {
    event.preventDefault();
    const payload = getFormPayload(form);
    const validationError = validatePayload(payload);
    if (validationError) {
      setFeedback(formFeedback, validationError);
      return;
    }

    publishButton.disabled = true;
    publishButton.textContent = "Publicando…";
    setFeedback(formFeedback);
    try {
      await apiRequest("/messages", { method: "POST", body: JSON.stringify(payload) });
      form.reset();
      document.querySelector("#rating").value = "5";
      updateCharacterCount();
      setFeedback(formFeedback, "Mensaje publicado correctamente.", true);
      await loadMessages();
    } catch (error) {
      setFeedback(formFeedback, error.message);
    } finally {
      publishButton.disabled = false;
      publishButton.textContent = "Publicar mensaje";
    }
  }

  function openEditDialog(message) {
    state.editingId = message.id;
    document.querySelector("#edit-student-name").value = message.student_name;
    document.querySelector("#edit-message").value = message.message;
    document.querySelector("#edit-category").value = message.category;
    document.querySelector("#edit-rating").value = message.rating;
    setFeedback(editFeedback);
    editDialog.showModal();
  }

  function closeEditDialog() {
    state.editingId = null;
    editDialog.close();
  }

  async function saveEdit(event) {
    event.preventDefault();
    const payload = getFormPayload(editForm);
    const validationError = validatePayload(payload);
    if (validationError) {
      setFeedback(editFeedback, validationError);
      return;
    }

    const saveButton = document.querySelector("#save-edit");
    saveButton.disabled = true;
    saveButton.textContent = "Guardando…";
    try {
      await apiRequest(`/messages/${encodeURIComponent(state.editingId)}`, {
        method: "PATCH",
        body: JSON.stringify(payload)
      });
      closeEditDialog();
      await loadMessages();
    } catch (error) {
      setFeedback(editFeedback, error.message);
    } finally {
      saveButton.disabled = false;
      saveButton.textContent = "Guardar cambios";
    }
  }

  async function deleteMessage(messageId) {
    if (!window.confirm("¿Quieres eliminar este mensaje? Esta acción no se puede deshacer.")) {
      return;
    }
    setFeedback(messagesFeedback);
    try {
      await apiRequest(`/messages/${encodeURIComponent(messageId)}`, { method: "DELETE" });
      setFeedback(messagesFeedback, "Mensaje eliminado correctamente.", true);
      await loadMessages();
    } catch (error) {
      setFeedback(messagesFeedback, error.message);
    }
  }

  messageInput.addEventListener("input", updateCharacterCount);
  form.addEventListener("submit", publishMessage);
  editForm.addEventListener("submit", saveEdit);
  refreshButton.addEventListener("click", loadMessages);
  categoryFilter.addEventListener("change", loadMessages);
  closeDialogButton.addEventListener("click", closeEditDialog);
  cancelEditButton.addEventListener("click", closeEditDialog);
  editDialog.addEventListener("cancel", () => { state.editingId = null; });

  async function initialize() {
    updateCharacterCount();
    const healthy = await checkHealth();
    if (healthy) {
      await loadMessages();
    }
  }

  initialize();
})();

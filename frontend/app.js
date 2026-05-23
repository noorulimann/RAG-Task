const SESSION_KEY = "rag_session_id";

let sessionId = localStorage.getItem(SESSION_KEY);
let pendingFiles = [];
let busy = false;

const els = {
  dropzone: document.getElementById("dropzone"),
  fileInput: document.getElementById("file-input"),
  dropLabel: document.getElementById("drop-label"),
  fileList: document.getElementById("file-list"),
  uploadBtn: document.getElementById("upload-btn"),
  uploadStatus: document.getElementById("upload-status"),
  newSessionBtn: document.getElementById("new-session-btn"),
  messages: document.getElementById("messages"),
  emptyState: document.getElementById("empty-state"),
  chatForm: document.getElementById("chat-form"),
  messageInput: document.getElementById("message-input"),
  sendBtn: document.getElementById("send-btn"),
};

async function api(path, options = {}) {
  const res = await fetch(path, options);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch (_) {
      detail = await res.text();
    }
    throw new Error(detail);
  }
  return res.json();
}

function setUploadStatus(text, isError = false) {
  els.uploadStatus.textContent = text;
  els.uploadStatus.classList.toggle("error", isError);
}

function renderFileList() {
  els.fileList.innerHTML = "";
  pendingFiles.forEach((f) => {
    const li = document.createElement("li");
    li.textContent = f.name;
    els.fileList.appendChild(li);
  });
  els.uploadBtn.disabled = pendingFiles.length === 0 || busy;
  els.dropLabel.textContent = pendingFiles.length
    ? `${pendingFiles.length} file(s) selected`
    : "Drop files here or click to browse";
}

function hideEmptyState() {
  els.emptyState.classList.add("hidden");
}

function appendMessage(role, content) {
  hideEmptyState();

  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;

  const label = document.createElement("span");
  label.className = "role";
  label.textContent = role === "user" ? "You" : "Assistant";
  wrap.appendChild(label);

  const body = document.createElement("div");
  body.className = "msg-body";
  body.textContent = content;
  wrap.appendChild(body);

  els.messages.appendChild(wrap);
  els.messages.scrollTop = els.messages.scrollHeight;
}

function showThinking() {
  const el = document.createElement("div");
  el.id = "thinking";
  el.className = "msg assistant thinking";
  el.innerHTML = '<span class="role">Assistant</span><div class="msg-body">Generating answer…</div>';
  els.messages.appendChild(el);
  els.messages.scrollTop = els.messages.scrollHeight;
}

function hideThinking() {
  document.getElementById("thinking")?.remove();
}

async function ensureSession() {
  if (sessionId) {
    try {
      await api(`/api/chat/${sessionId}/history`);
      return sessionId;
    } catch (_) {
      sessionId = null;
    }
  }

  const data = await api("/api/sessions", { method: "POST" });
  sessionId = data.session_id;
  localStorage.setItem(SESSION_KEY, sessionId);
  return sessionId;
}

async function loadHistory() {
  const data = await api(`/api/chat/${sessionId}/history`);
  els.messages.innerHTML = "";
  if (!data.messages.length) {
    els.emptyState.classList.remove("hidden");
    els.messages.appendChild(els.emptyState);
    return;
  }
  hideEmptyState();
  data.messages.forEach((m) => appendMessage(m.role, m.content));
}

async function init() {
  await ensureSession();
  await loadHistory();
  els.sendBtn.disabled = false;
}

async function uploadFiles() {
  if (!pendingFiles.length || busy) return;

  busy = true;
  els.uploadBtn.disabled = true;
  setUploadStatus("Indexing documents…");

  const form = new FormData();
  form.append("session_id", sessionId);
  pendingFiles.forEach((f) => form.append("files", f));

  try {
    const result = await api("/api/ingest", { method: "POST", body: form });
    pendingFiles = [];
    renderFileList();
    setUploadStatus(`Indexed ${result.files_processed.join(", ")} (${result.chunks_added} chunks).`);
    els.sendBtn.disabled = false;
  } catch (err) {
    setUploadStatus(err.message, true);
  } finally {
    busy = false;
    els.uploadBtn.disabled = pendingFiles.length === 0;
  }
}

async function sendMessage(text) {
  if (!text.trim() || busy) return;

  busy = true;
  els.sendBtn.disabled = true;
  els.messageInput.disabled = true;
  appendMessage("user", text);
  els.messageInput.value = "";
  showThinking();

  try {
    const reply = await api("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, message: text }),
    });
    hideThinking();
    appendMessage("assistant", reply.answer);
  } catch (err) {
    hideThinking();
    appendMessage("assistant", `Error: ${err.message}`);
  } finally {
    busy = false;
    els.sendBtn.disabled = false;
    els.messageInput.disabled = false;
    els.messageInput.focus();
  }
}

async function startNewSession() {
  if (busy) return;
  if (sessionId && !confirm("Start a new session? Uploaded documents and chat history will be cleared.")) {
    return;
  }

  if (sessionId) {
    try {
      await api(`/api/sessions/${sessionId}`, { method: "DELETE" });
    } catch (_) {}
  }

  localStorage.removeItem(SESSION_KEY);
  sessionId = null;
  pendingFiles = [];
  renderFileList();
  setUploadStatus("");

  await ensureSession();
  els.messages.innerHTML = "";
  els.emptyState.classList.remove("hidden");
  els.messages.appendChild(els.emptyState);
}

els.dropzone.addEventListener("click", () => els.fileInput.click());

els.fileInput.addEventListener("change", () => {
  pendingFiles = Array.from(els.fileInput.files);
  els.fileInput.value = "";
  renderFileList();
});

els.dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  els.dropzone.classList.add("dragover");
});

els.dropzone.addEventListener("dragleave", () => {
  els.dropzone.classList.remove("dragover");
});

els.dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  els.dropzone.classList.remove("dragover");
  const allowed = [".pdf", ".docx", ".txt"];
  pendingFiles = Array.from(e.dataTransfer.files).filter((f) =>
    allowed.some((ext) => f.name.toLowerCase().endsWith(ext))
  );
  if (!pendingFiles.length) {
    setUploadStatus("Only PDF, DOCX, and TXT files are supported.", true);
    return;
  }
  renderFileList();
});

els.uploadBtn.addEventListener("click", uploadFiles);

els.chatForm.addEventListener("submit", (e) => {
  e.preventDefault();
  sendMessage(els.messageInput.value);
});

els.messageInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    els.chatForm.requestSubmit();
  }
});

els.newSessionBtn.addEventListener("click", startNewSession);

init().catch((err) => setUploadStatus(`Failed to connect: ${err.message}`, true));

(() => {
  const userIdInput = document.getElementById("user-id-input");
  const threadIdInput = document.getElementById("thread-id-input");
  const loadThreadBtn = document.getElementById("load-thread-btn");
  const newThreadBtn = document.getElementById("new-thread-btn");
  const chatForm = document.getElementById("chat-form");
  const messageInput = document.getElementById("message-input");
  const sendBtn = document.getElementById("send-btn");
  const chatMessages = document.getElementById("chat-messages");
  const toolTracesEl = document.getElementById("tool-traces");
  const traceCountEl = document.getElementById("trace-count");
  const preferencesListEl = document.getElementById("preferences-list");
  const prefsNamespaceEl = document.getElementById("prefs-namespace");
  const refreshPrefsBtn = document.getElementById("refresh-prefs-btn");
  const clearPrefsBtn = document.getElementById("clear-prefs-btn");
  const healthPill = document.getElementById("health-pill");
  const statusDetails = document.getElementById("status-details");
  const sessionIndicator = document.getElementById("session-indicator");

  let threadCounter = 1;

  function currentUserId() {
    return (userIdInput.value || "cairo_demo_user").trim();
  }

  function currentThreadId() {
    return (threadIdInput.value || "thread-demo-1").trim();
  }

  function updateSessionIndicators() {
    const uid = currentUserId();
    const tid = currentThreadId();
    sessionIndicator.textContent = `user: ${uid} | thread: ${tid}`;
    prefsNamespaceEl.textContent = `Namespace: ("preferences", "${uid}")`;
  }

  function clearChatView(placeholderText) {
    chatMessages.innerHTML = "";
    if (placeholderText) {
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = placeholderText;
      chatMessages.appendChild(empty);
    }
  }

  function appendMessage(role, content) {
    const existingEmpty = chatMessages.querySelector(".empty-state");
    if (existingEmpty) {
      existingEmpty.remove();
    }

    const wrapper = document.createElement("div");
    wrapper.className = `message message-${role}`;

    const roleLabel = document.createElement("span");
    roleLabel.className = "message-role";
    roleLabel.textContent = role;

    const body = document.createElement("div");
    body.textContent = content;

    wrapper.appendChild(roleLabel);
    wrapper.appendChild(body);
    chatMessages.appendChild(wrapper);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  function formatOutput(raw) {
    if (!raw) {
      return "(no output)";
    }
    try {
      return JSON.stringify(JSON.parse(raw), null, 2);
    } catch {
      return raw;
    }
  }

  function renderToolTraces(traces) {
    toolTracesEl.innerHTML = "";
    traceCountEl.textContent = `${traces.length} call${traces.length === 1 ? "" : "s"}`;

    if (!traces.length) {
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = "No tool calls were executed for this turn.";
      toolTracesEl.appendChild(empty);
      return;
    }

    traces.forEach((trace) => {
      const card = document.createElement("div");
      card.className = "trace-card";

      const header = document.createElement("div");
      header.className = "trace-header";

      const name = document.createElement("span");
      name.className = "trace-name";
      name.textContent = trace.name;

      const badge = document.createElement("span");
      badge.className = `trace-status ${trace.status === "error" ? "trace-status-error" : ""}`;
      badge.textContent = trace.status;

      header.appendChild(name);
      header.appendChild(badge);
      card.appendChild(header);

      const argsPre = document.createElement("pre");
      argsPre.className = "trace-block";
      argsPre.textContent = `args: ${JSON.stringify(trace.args || {}, null, 2)}`;
      card.appendChild(argsPre);

      const outputPre = document.createElement("pre");
      outputPre.className = "trace-block";
      outputPre.textContent = `output:\n${formatOutput(trace.output)}`;
      card.appendChild(outputPre);

      toolTracesEl.appendChild(card);
    });
  }

  function renderPreferences(preferences) {
    preferencesListEl.innerHTML = "";
    updateSessionIndicators();

    if (!preferences.length) {
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = "No long-term preferences stored for this user yet.";
      preferencesListEl.appendChild(empty);
      return;
    }

    preferences.forEach((pref) => {
      const card = document.createElement("div");
      card.className = "pref-card";

      const header = document.createElement("div");
      header.className = "pref-header";

      const keyEl = document.createElement("span");
      keyEl.className = "pref-key";
      keyEl.textContent = pref.key;

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn btn-danger";
      delBtn.textContent = "Delete";
      delBtn.addEventListener("click", () => deletePreference(pref.key));

      header.appendChild(keyEl);
      header.appendChild(delBtn);

      const valueEl = document.createElement("p");
      valueEl.className = "pref-value";
      valueEl.textContent = pref.value;

      const metaEl = document.createElement("div");
      metaEl.className = "pref-meta";
      metaEl.textContent = `category: ${pref.category}`;

      card.appendChild(header);
      card.appendChild(valueEl);
      card.appendChild(metaEl);
      preferencesListEl.appendChild(card);
    });
  }

  async function fetchHealth() {
    try {
      const res = await fetch("/api/health");
      const data = await res.json();
      if (data.status === "ok") {
        healthPill.className = "health-pill health-ok";
        healthPill.textContent = `Online (${data.mode})`;
      } else {
        healthPill.className = "health-pill health-degraded";
        healthPill.textContent = "Degraded (check .env)";
      }
      const docs = data.document_count !== null && data.document_count !== undefined
        ? `${data.document_count} docs`
        : "n/a docs";
      statusDetails.textContent =
        `chat=${data.chat_model} | embed=${data.embedding_model} | db=${data.database}.${data.vector_collection} (${docs}) | index=${data.vector_index}`;
    } catch (err) {
      healthPill.className = "health-pill health-degraded";
      healthPill.textContent = "Offline";
      statusDetails.textContent = `Failed to reach /api/health: ${err.message}`;
    }
  }

  async function refreshPreferences() {
    const uid = currentUserId();
    updateSessionIndicators();
    try {
      const res = await fetch(`/api/users/${encodeURIComponent(uid)}/preferences`);
      if (!res.ok) {
        return;
      }
      const data = await res.json();
      renderPreferences(data.preferences || []);
    } catch {
      // Keep current view if backend is temporarily unavailable.
    }
  }

  async function deletePreference(key) {
    const uid = currentUserId();
    const query = key ? `?key=${encodeURIComponent(key)}` : "";
    const res = await fetch(`/api/users/${encodeURIComponent(uid)}/preferences${query}`, {
      method: "DELETE",
    });
    if (res.ok) {
      const data = await res.json();
      renderPreferences(data.preferences || []);
    }
  }

  async function loadThreadHistory() {
    const tid = currentThreadId();
    updateSessionIndicators();
    const res = await fetch(`/api/threads/${encodeURIComponent(tid)}`);
    if (!res.ok) {
      clearChatView(`Could not load thread "${tid}".`);
      return;
    }
    const data = await res.json();
    clearChatView();
    const visibleMessages = (data.messages || []).filter(
      (msg) => (msg.role === "user" || msg.role === "assistant") && msg.content
    );
    if (!visibleMessages.length) {
      clearChatView(`Thread "${tid}" has no saved messages yet.`);
    } else {
      visibleMessages.forEach((msg) => appendMessage(msg.role, msg.content));
    }
    renderToolTraces(data.tool_calls || []);
    await refreshPreferences();
  }

  async function sendMessage(text) {
    const message = text.trim();
    if (!message) {
      return;
    }

    const uid = currentUserId();
    const tid = currentThreadId();
    updateSessionIndicators();
    appendMessage("user", message);

    sendBtn.disabled = true;
    messageInput.disabled = true;

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: uid,
          thread_id: tid,
          message,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        appendMessage("system", `Error: ${data.detail || res.statusText}`);
        return;
      }
      appendMessage("assistant", data.reply || "(empty response)");
      renderToolTraces(data.tool_calls || []);
      renderPreferences(data.preferences || []);
    } catch (err) {
      appendMessage("system", `Network error: ${err.message}`);
    } finally {
      sendBtn.disabled = false;
      messageInput.disabled = false;
      messageInput.focus();
    }
  }

  chatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const text = messageInput.value;
    messageInput.value = "";
    sendMessage(text);
  });

  loadThreadBtn.addEventListener("click", () => {
    loadThreadHistory();
  });

  newThreadBtn.addEventListener("click", () => {
    threadCounter += 1;
    const suffix = Math.random().toString(36).slice(2, 6);
    threadIdInput.value = `thread-demo-${threadCounter}-${suffix}`;
    updateSessionIndicators();
    clearChatView(
      `Started fresh MongoDBSaver thread "${currentThreadId()}" while keeping user "${currentUserId()}" and MongoDBStore long-term memory.`
    );
    renderToolTraces([]);
    refreshPreferences();
  });

  refreshPrefsBtn.addEventListener("click", () => {
    refreshPreferences();
  });

  clearPrefsBtn.addEventListener("click", () => {
    deletePreference(null);
  });

  userIdInput.addEventListener("change", () => {
    updateSessionIndicators();
    refreshPreferences();
  });

  threadIdInput.addEventListener("change", () => {
    updateSessionIndicators();
  });

  document.querySelectorAll(".prompt-chip").forEach((button) => {
    button.addEventListener("click", () => {
      const prompt = button.getAttribute("data-prompt");
      if (prompt) {
        sendMessage(prompt);
      }
    });
  });

  updateSessionIndicators();
  fetchHealth();
  refreshPreferences();
})();

(() => {
  const userIdInput = document.getElementById("user-id-input");
  const threadIdInput = document.getElementById("thread-id-input");
  const loadThreadBtn = document.getElementById("load-thread-btn");
  const newThreadBtn = document.getElementById("new-thread-btn");
  const chatForm = document.getElementById("chat-form");
  const messageInput = document.getElementById("message-input");
  const sendBtn = document.getElementById("send-btn");
  const chatMessages = document.getElementById("chat-messages");
  const jumpLatestBtn = document.getElementById("jump-latest-btn");
  const toolTracesEl = document.getElementById("tool-traces");
  const thinkingOutputEl = document.getElementById("thinking-output");
  const thinkingStatusEl = document.getElementById("thinking-status");
  const traceCountEl = document.getElementById("trace-count");
  const preferencesListEl = document.getElementById("preferences-list");
  const prefsNamespaceEl = document.getElementById("prefs-namespace");
  const refreshPrefsBtn = document.getElementById("refresh-prefs-btn");
  const clearPrefsBtn = document.getElementById("clear-prefs-btn");
  const healthPill = document.getElementById("health-pill");
  const statusDetails = document.getElementById("status-details");
  const sessionIndicator = document.getElementById("session-indicator");

  const promptChips = document.querySelectorAll(".prompt-chip");

  const MAX_INPUT_HEIGHT = 168;
  const STICK_THRESHOLD_PX = 80;

  let threadCounter = 1;
  let busy = false;

  // ---------------------------------------------------------------------------
  // Helpers
  // ---------------------------------------------------------------------------

  function currentUserId() {
    return userIdInput.value.trim() || "cairo_demo_user";
  }

  function currentThreadId() {
    return threadIdInput.value.trim() || "thread-demo-1";
  }

  async function readJson(res) {
    // Error responses from proxies or crashes may be HTML or plain text, not JSON.
    try {
      return await res.json();
    } catch {
      return null;
    }
  }

  function errorDetail(res, data) {
    if (data && typeof data.detail === "string") {
      return data.detail;
    }
    if (data && Array.isArray(data.detail) && data.detail.length) {
      return data.detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
    }
    return `${res.status} ${res.statusText}`.trim();
  }

  function emptyState(text) {
    const el = document.createElement("div");
    el.className = "empty-state";
    el.textContent = text;
    return el;
  }

  function isNearBottom(el) {
    return el.scrollHeight - el.scrollTop - el.clientHeight < STICK_THRESHOLD_PX;
  }

  // ---------------------------------------------------------------------------
  // Minimal, safe markdown renderer (HTML is escaped before any formatting).
  // ---------------------------------------------------------------------------

  function escapeHtml(text) {
    return text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function renderInline(text) {
    // Split on inline code first so no formatting is applied inside backticks.
    return text
      .split(/(`[^`\n]+`)/g)
      .map((part) => {
        if (part.length > 2 && part.startsWith("`") && part.endsWith("`")) {
          return `<code>${escapeHtml(part.slice(1, -1))}</code>`;
        }
        return escapeHtml(part)
          .replace(
            /\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)/g,
            '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
          )
          .replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>")
          .replace(/__([^_\n]+)__/g, "<strong>$1</strong>")
          .replace(/(^|[^*\w])\*([^*\n]+)\*(?!\w)/g, "$1<em>$2</em>")
          .replace(/(^|[^_\w])_([^_\n]+)_(?!\w)/g, "$1<em>$2</em>");
      })
      .join("");
  }

  function renderBlocks(text) {
    const lines = text.split("\n");
    const html = [];
    let paragraph = [];
    let list = null; // { tag: "ul" | "ol", items: [] }

    const flushParagraph = () => {
      if (paragraph.length) {
        html.push(`<p>${paragraph.map(renderInline).join("<br>")}</p>`);
        paragraph = [];
      }
    };
    const flushList = () => {
      if (list) {
        const items = list.items.map((item) => `<li>${renderInline(item)}</li>`).join("");
        html.push(`<${list.tag}>${items}</${list.tag}>`);
        list = null;
      }
    };

    for (const line of lines) {
      const heading = line.match(/^\s{0,3}(#{1,6})\s+(.*)$/);
      const bullet = line.match(/^\s*[-*+]\s+(.*)$/);
      const ordered = line.match(/^\s*\d+[.)]\s+(.*)$/);
      const quote = line.match(/^\s*>\s?(.*)$/);

      if (!line.trim()) {
        flushParagraph();
        flushList();
      } else if (heading) {
        flushParagraph();
        flushList();
        const level = Math.min(heading[1].length + 2, 6);
        html.push(`<h${level}>${renderInline(heading[2])}</h${level}>`);
      } else if (bullet || ordered) {
        flushParagraph();
        const tag = bullet ? "ul" : "ol";
        if (list && list.tag !== tag) {
          flushList();
        }
        list = list || { tag, items: [] };
        list.items.push((bullet || ordered)[1]);
      } else if (quote) {
        flushParagraph();
        flushList();
        html.push(`<blockquote>${renderInline(quote[1])}</blockquote>`);
      } else if (list && /^\s{2,}\S/.test(line)) {
        // Indented continuation of the previous list item.
        list.items[list.items.length - 1] += ` ${line.trim()}`;
      } else {
        flushList();
        paragraph.push(line);
      }
    }
    flushParagraph();
    flushList();
    return html.join("");
  }

  function renderMarkdown(text) {
    // Fenced code blocks; an unterminated fence (mid-stream) renders as code too.
    const parts = text.split(/```/);
    return parts
      .map((part, index) => {
        if (index % 2 === 0) {
          return renderBlocks(part);
        }
        const newline = part.indexOf("\n");
        const code = newline === -1 ? "" : part.slice(newline + 1);
        return `<pre class="code-block"><code>${escapeHtml(code.replace(/\n$/, ""))}</code></pre>`;
      })
      .join("");
  }

  // ---------------------------------------------------------------------------
  // Chat view and auto-scroll
  // ---------------------------------------------------------------------------

  let stickToBottom = true;

  function scrollChatToBottom(force = false) {
    if (force) {
      stickToBottom = true;
    }
    if (stickToBottom) {
      chatMessages.scrollTop = chatMessages.scrollHeight;
    }
    jumpLatestBtn.hidden = stickToBottom;
  }

  chatMessages.addEventListener(
    "scroll",
    () => {
      stickToBottom = isNearBottom(chatMessages);
      jumpLatestBtn.hidden = stickToBottom;
    },
    { passive: true }
  );

  jumpLatestBtn.addEventListener("click", () => {
    chatMessages.scrollTo({ top: chatMessages.scrollHeight, behavior: "smooth" });
    stickToBottom = true;
    jumpLatestBtn.hidden = true;
  });

  function updateSessionIndicators() {
    const uid = currentUserId();
    const tid = currentThreadId();
    sessionIndicator.textContent = `user: ${uid} | thread: ${tid}`;
    sessionIndicator.title = sessionIndicator.textContent;
    prefsNamespaceEl.textContent = `Namespace: ("preferences", "${uid}")`;
  }

  function clearChatView(placeholderText) {
    chatMessages.innerHTML = "";
    if (placeholderText) {
      chatMessages.appendChild(emptyState(placeholderText));
    }
    stickToBottom = true;
    jumpLatestBtn.hidden = true;
  }

  function createMessage(role) {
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
    body.className = "message-body";

    wrapper.appendChild(roleLabel);
    wrapper.appendChild(body);
    chatMessages.appendChild(wrapper);
    return { wrapper, body };
  }

  function appendMessage(role, content) {
    const { body } = createMessage(role);
    if (role === "assistant") {
      body.innerHTML = renderMarkdown(content);
    } else {
      body.textContent = content;
    }
    scrollChatToBottom();
    return body;
  }

  // A streaming assistant bubble: text is buffered and rendered at most once per frame.
  function createStreamingReply() {
    const { wrapper, body } = createMessage("assistant");
    wrapper.classList.add("is-streaming");

    const status = document.createElement("div");
    status.className = "message-status";
    status.innerHTML = '<span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span>';
    const statusText = document.createElement("span");
    statusText.textContent = "Thinking…";
    status.appendChild(statusText);
    wrapper.appendChild(status);

    let text = "";
    let frame = 0;
    let needsBreak = false;

    const render = () => {
      frame = 0;
      body.innerHTML = renderMarkdown(text);
      scrollChatToBottom();
    };
    const schedule = () => {
      if (!frame) {
        frame = requestAnimationFrame(render);
      }
    };

    scrollChatToBottom(true);

    return {
      get text() {
        return text;
      },
      append(chunk) {
        if (needsBreak && text && !text.endsWith("\n")) {
          text += "\n\n";
        }
        needsBreak = false;
        text += chunk;
        status.hidden = true;
        schedule();
      },
      setStatus(label) {
        statusText.textContent = label;
        status.hidden = false;
        // Text streamed before a tool call is a separate thought from text after it.
        needsBreak = true;
        scrollChatToBottom();
      },
      finish(fallbackText) {
        if (frame) {
          cancelAnimationFrame(frame);
        }
        if (!text && fallbackText) {
          text = fallbackText;
        }
        wrapper.classList.remove("is-streaming");
        status.remove();
        if (text) {
          render();
        } else {
          wrapper.remove();
        }
      },
    };
  }

  // ---------------------------------------------------------------------------
  // Thinking panel
  // ---------------------------------------------------------------------------

  let thinkingBuffer = "";
  let thinkingFrame = 0;

  function resetThinking() {
    if (thinkingFrame) {
      cancelAnimationFrame(thinkingFrame);
      thinkingFrame = 0;
    }
    thinkingBuffer = "";
    thinkingOutputEl.innerHTML = "";
    thinkingStatusEl.textContent = "idle";
    thinkingStatusEl.classList.remove("is-active");
    thinkingOutputEl.appendChild(emptyState("No reasoning trace emitted for this turn."));
  }

  function flushThinking() {
    thinkingFrame = 0;
    let stream = thinkingOutputEl.querySelector(".thinking-stream");
    if (!stream) {
      thinkingOutputEl.innerHTML = "";
      stream = document.createElement("pre");
      stream.className = "thinking-stream";
      thinkingOutputEl.appendChild(stream);
    }
    const stick = isNearBottom(thinkingOutputEl);
    stream.appendChild(document.createTextNode(thinkingBuffer));
    thinkingBuffer = "";
    if (stick) {
      thinkingOutputEl.scrollTop = thinkingOutputEl.scrollHeight;
    }
  }

  function appendThinking(text) {
    thinkingBuffer += text;
    thinkingStatusEl.textContent = "thinking…";
    thinkingStatusEl.classList.add("is-active");
    if (!thinkingFrame) {
      thinkingFrame = requestAnimationFrame(flushThinking);
    }
  }

  // ---------------------------------------------------------------------------
  // Tool traces
  // ---------------------------------------------------------------------------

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

  function setTraceCount() {
    const count = toolTracesEl.querySelectorAll(".trace-card").length;
    traceCountEl.textContent = `${count} call${count === 1 ? "" : "s"}`;
  }

  function buildTraceCard(trace, pending) {
    const card = document.createElement("div");
    card.className = "trace-card";
    card.dataset.callId = trace.tool_call_id;

    const header = document.createElement("div");
    header.className = "trace-header";

    const name = document.createElement("span");
    name.className = "trace-name";
    name.textContent = trace.name;

    const badge = document.createElement("span");
    let badgeClass = "";
    if (pending) {
      badgeClass = "trace-status-running";
    } else if (trace.status === "error") {
      badgeClass = "trace-status-error";
    }
    badge.className = `trace-status ${badgeClass}`.trim();
    badge.textContent = pending ? "running" : trace.status;

    header.appendChild(name);
    header.appendChild(badge);
    card.appendChild(header);

    const argsPre = document.createElement("pre");
    argsPre.className = "trace-block";
    argsPre.textContent = `args: ${JSON.stringify(trace.args || {}, null, 2)}`;
    card.appendChild(argsPre);

    if (!pending) {
      const outputPre = document.createElement("pre");
      outputPre.className = "trace-block";
      outputPre.textContent = `output:\n${formatOutput(trace.output)}`;
      card.appendChild(outputPre);
    }
    return card;
  }

  function upsertTrace(trace, pending) {
    const existingEmpty = toolTracesEl.querySelector(".empty-state");
    if (existingEmpty) {
      existingEmpty.remove();
    }
    const card = buildTraceCard(trace, pending);
    const existing = [...toolTracesEl.querySelectorAll(".trace-card")].find(
      (el) => el.dataset.callId === trace.tool_call_id
    );
    if (existing) {
      existing.replaceWith(card);
    } else {
      toolTracesEl.appendChild(card);
      toolTracesEl.scrollTop = toolTracesEl.scrollHeight;
    }
    setTraceCount();
  }

  function renderToolTraces(traces, emptyText = "No tool calls were executed for this turn.") {
    toolTracesEl.innerHTML = "";
    if (!traces.length) {
      toolTracesEl.appendChild(emptyState(emptyText));
    } else {
      traces.forEach((trace) => toolTracesEl.appendChild(buildTraceCard(trace, false)));
    }
    setTraceCount();
  }

  // ---------------------------------------------------------------------------
  // Preferences
  // ---------------------------------------------------------------------------

  function renderPreferences(preferences) {
    preferencesListEl.innerHTML = "";
    updateSessionIndicators();

    if (!preferences.length) {
      preferencesListEl.appendChild(
        emptyState("No long-term preferences stored for this user yet.")
      );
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

  // ---------------------------------------------------------------------------
  // API calls
  // ---------------------------------------------------------------------------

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
      const docs =
        data.document_count !== null && data.document_count !== undefined
          ? `${data.document_count} docs`
          : "n/a docs";
      statusDetails.textContent = `chat=${data.chat_model} | embed=${data.embedding_model} | db=${data.database}.${data.vector_collection} (${docs}) | index=${data.vector_index}`;
      statusDetails.title = statusDetails.textContent;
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
    try {
      const res = await fetch(`/api/users/${encodeURIComponent(uid)}/preferences${query}`, {
        method: "DELETE",
      });
      const data = await readJson(res);
      if (!res.ok || !data) {
        appendMessage("system", `Could not delete preferences: ${errorDetail(res, data)}`);
        return;
      }
      renderPreferences(data.preferences || []);
    } catch (err) {
      appendMessage("system", `Network error while deleting preferences: ${err.message}`);
    }
  }

  async function loadThreadHistory() {
    const tid = currentThreadId();
    updateSessionIndicators();
    let res;
    let data;
    try {
      res = await fetch(`/api/threads/${encodeURIComponent(tid)}`);
      data = await readJson(res);
    } catch (err) {
      clearChatView(`Could not load thread "${tid}": ${err.message}`);
      return;
    }
    if (!res.ok || !data) {
      clearChatView(`Could not load thread "${tid}": ${errorDetail(res, data)}`);
      return;
    }
    clearChatView();
    const visibleMessages = (data.messages || []).filter(
      (msg) => (msg.role === "user" || msg.role === "assistant") && msg.content
    );
    if (!visibleMessages.length) {
      clearChatView(`Thread "${tid}" has no saved messages yet.`);
    } else {
      visibleMessages.forEach((msg) => appendMessage(msg.role, msg.content));
      scrollChatToBottom(true);
    }
    renderToolTraces(data.tool_calls || []);
    await refreshPreferences();
  }

  async function* readSseEvents(res) {
    // Yields parsed JSON payloads from `data: {...}` server-sent event frames.
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) {
        return;
      }
      buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
      const frames = buffer.split("\n\n");
      buffer = frames.pop();
      for (const frame of frames) {
        if (frame.startsWith("data: ")) {
          try {
            yield JSON.parse(frame.slice(6));
          } catch {
            // Skip a malformed frame instead of aborting the whole turn.
          }
        }
      }
    }
  }

  // ---------------------------------------------------------------------------
  // Sending
  // ---------------------------------------------------------------------------

  function setBusy(value) {
    // Block every way of sending while a turn runs, so turns on a thread never overlap.
    // The textarea stays editable so the next message can be drafted meanwhile.
    busy = value;
    sendBtn.disabled = value;
    sendBtn.textContent = value ? "Sending…" : "Send";
    chatForm.classList.toggle("is-busy", value);
    promptChips.forEach((chip) => {
      chip.disabled = value;
    });
  }

  async function sendMessage(text) {
    const message = text.trim();
    if (!message || busy) {
      return false;
    }

    const uid = currentUserId();
    const tid = currentThreadId();
    updateSessionIndicators();
    appendMessage("user", message);
    scrollChatToBottom(true);
    setBusy(true);
    resetThinking();
    renderToolTraces([], "Waiting for tool calls…");

    const reply = createStreamingReply();
    let finished = false;

    try {
      const res = await fetch("/api/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
        body: JSON.stringify({ user_id: uid, thread_id: tid, message }),
      });
      if (!res.ok) {
        reply.finish();
        finished = true;
        appendMessage("system", `Error: ${errorDetail(res, await readJson(res))}`);
        return true;
      }

      let sawThinking = false;
      for await (const event of readSseEvents(res)) {
        if (event.type === "thinking") {
          sawThinking = true;
          appendThinking(event.content);
          if (!reply.text) {
            reply.setStatus("Reasoning…");
          }
        } else if (event.type === "token") {
          reply.append(event.content);
        } else if (event.type === "tool_call") {
          upsertTrace(event.tool_call, true);
          reply.setStatus(`Calling ${event.tool_call.name}…`);
        } else if (event.type === "tool_result") {
          upsertTrace(event.tool_call, false);
          reply.setStatus("Reading tool results…");
        } else if (event.type === "error") {
          reply.finish();
          finished = true;
          appendMessage("system", `Error: ${event.detail}`);
        } else if (event.type === "done") {
          reply.finish(event.reply || "(empty response)");
          finished = true;
          if (thinkingFrame) {
            cancelAnimationFrame(thinkingFrame);
            flushThinking();
          }
          thinkingStatusEl.textContent = sawThinking ? "done" : "idle";
          thinkingStatusEl.classList.remove("is-active");
          renderToolTraces(event.tool_calls || []);
          renderPreferences(event.preferences || []);
        }
      }
      if (!finished) {
        reply.finish();
        finished = true;
      }
    } catch (err) {
      if (!finished) {
        reply.finish();
      }
      appendMessage("system", `Network error: ${err.message}`);
    } finally {
      setBusy(false);
      thinkingStatusEl.classList.remove("is-active");
    }
    return true;
  }

  // ---------------------------------------------------------------------------
  // Composer
  // ---------------------------------------------------------------------------

  function autoGrowInput() {
    messageInput.style.height = "auto";
    const next = Math.min(messageInput.scrollHeight, MAX_INPUT_HEIGHT);
    messageInput.style.height = `${next}px`;
    messageInput.style.overflowY = messageInput.scrollHeight > MAX_INPUT_HEIGHT ? "auto" : "hidden";
  }

  function submitComposer() {
    if (busy || !messageInput.value.trim()) {
      return;
    }
    const text = messageInput.value;
    messageInput.value = "";
    autoGrowInput();
    sendMessage(text);
  }

  chatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    submitComposer();
  });

  messageInput.addEventListener("input", autoGrowInput);

  messageInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      submitComposer();
    }
  });

  // ---------------------------------------------------------------------------
  // Controls
  // ---------------------------------------------------------------------------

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
    renderToolTraces([], "Tool invocations for the active turn appear here.");
    resetThinking();
    refreshPreferences();
  });

  refreshPrefsBtn.addEventListener("click", () => {
    refreshPreferences();
  });

  clearPrefsBtn.addEventListener("click", () => {
    const uid = currentUserId();
    if (window.confirm(`Delete all long-term preferences for "${uid}"? This cannot be undone.`)) {
      deletePreference(null);
    }
  });

  userIdInput.addEventListener("change", () => {
    updateSessionIndicators();
    refreshPreferences();
  });

  threadIdInput.addEventListener("change", () => {
    updateSessionIndicators();
  });

  promptChips.forEach((button) => {
    button.addEventListener("click", () => {
      const prompt = button.getAttribute("data-prompt");
      if (prompt) {
        sendMessage(prompt);
      }
    });
  });

  updateSessionIndicators();
  autoGrowInput();
  fetchHealth();
  refreshPreferences();
})();

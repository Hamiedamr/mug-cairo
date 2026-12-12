(() => {
  const userIdInput = document.getElementById("user-id-input");
  const threadIdInput = document.getElementById("thread-id-input");
  const loadThreadBtn = document.getElementById("load-thread-btn");
  const newThreadBtn = document.getElementById("new-thread-btn");

  const sessionTriggerBtn = document.getElementById("session-trigger-btn");
  const sessionPopover = document.getElementById("session-popover");
  const sessionUserLabel = document.getElementById("session-user-label");
  const sessionThreadLabel = document.getElementById("session-thread-label");
  const recentUsersList = document.getElementById("recent-users-list");
  const recentThreadsList = document.getElementById("recent-threads-list");

  const healthPill = document.getElementById("health-pill");
  const healthLabel = document.getElementById("health-label");
  const healthPopover = document.getElementById("health-popover");
  const diagModeEl = document.getElementById("diag-mode");
  const diagChatModelEl = document.getElementById("diag-chat-model");
  const diagEmbedModelEl = document.getElementById("diag-embed-model");
  const diagCollectionEl = document.getElementById("diag-collection");
  const diagDocsEl = document.getElementById("diag-docs");
  const diagIndexEl = document.getElementById("diag-index");
  const statusDetails = document.getElementById("status-details");

  const themeToggleBtn = document.getElementById("theme-toggle-btn");
  const themeColorMeta = document.getElementById("theme-color-meta");

  const workspace = document.getElementById("workspace");
  const mobileTabBtns = document.querySelectorAll(".mobile-tab-btn");
  const mobileActivityDot = document.getElementById("mobile-activity-dot");

  const chatMessages = document.getElementById("chat-messages");
  const welcomeState = document.getElementById("welcome-state");
  const welcomeContextNote = document.getElementById("welcome-context-note");
  const quickStrip = document.getElementById("quick-strip");
  const jumpLatestBtn = document.getElementById("jump-latest-btn");
  const chatForm = document.getElementById("chat-form");
  const messageInput = document.getElementById("message-input");
  const sendBtn = document.getElementById("send-btn");
  const stopBtn = document.getElementById("stop-btn");

  const thinkingCardEl = document.getElementById("thinking-card");
  const thinkingOutputEl = document.getElementById("thinking-output");
  const thinkingStatusEl = document.getElementById("thinking-status");
  const thinkingPreviewEl = document.getElementById("thinking-preview");
  const activityStatusEl = document.getElementById("activity-status");
  const traceCountEl = document.getElementById("trace-count");
  const toolTracesEl = document.getElementById("tool-traces");

  const preferencesListEl = document.getElementById("preferences-list");
  const prefsNamespaceEl = document.getElementById("prefs-namespace");
  const prefsCountEl = document.getElementById("prefs-count");
  const refreshPrefsBtn = document.getElementById("refresh-prefs-btn");
  const clearPrefsBtn = document.getElementById("clear-prefs-btn");
  const cancelClearBtn = document.getElementById("cancel-clear-btn");

  const toastContainer = document.getElementById("toast-container");
  const promptChips = document.querySelectorAll(".prompt-chip");

  const MAX_INPUT_HEIGHT = 168;
  const STICK_THRESHOLD_PX = 80;
  const THEME_STORAGE_KEY = "mug_cairo_theme";
  const RECENT_THREADS_KEY = "mug_cairo_recent_threads";
  const RECENT_USERS_KEY = "mug_cairo_recent_users";
  const MAX_RECENT_THREADS = 10;
  const MAX_RECENT_USERS = 6;

  let threadCounter = 1;
  let busy = false;
  let activeAbortController = null;
  let stickToBottom = true;
  let clearArmedTimer = 0;
  const completedSteps = new Set();
  const knownPrefsByUser = new Map();

  // ---------------------------------------------------------------------------
  // Inline SVG Icons (strictly ASCII, zero Unicode emojis)
  // ---------------------------------------------------------------------------

  const ICONS = {
    leaf: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2.5C8.5 7 6.5 10.5 6.5 14a5.5 5.5 0 0 0 11 0c0-3.5-2-7-5.5-11.5z"/><path d="M12 10v11.5"/></svg>',
    search: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
    bookmark: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>',
    database: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/></svg>',
    wrench: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>',
    brain: '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96.44 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 1.98-3A2.5 2.5 0 0 1 9.5 2Z"/><path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96.44 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-1.98-3A2.5 2.5 0 0 0 14.5 2Z"/></svg>',
    chevron: '<svg class="card-chevron" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>',
    check: '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>',
    copy: '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    trash: '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>',
    info: '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>',
  };

  const TOOL_META = {
    search_knowledge_base: {
      label: "Search Knowledge Base",
      icon: "search",
      summarize: (args) => (args && args.query ? String(args.query) : "Vector similarity query"),
    },
    save_preference: {
      label: "Save Preference",
      icon: "bookmark",
      summarize: (args) => {
        if (!args) return "Write to MongoDBStore";
        if (args.key && args.value) return `${args.key} = ${args.value}`;
        return args.key || args.value || "Write to MongoDBStore";
      },
    },
    get_preferences: {
      label: "Read Preferences",
      icon: "database",
      summarize: (args) =>
        args && args.category ? `category: ${args.category}` : "Fetch MongoDBStore namespace",
    },
  };

  // ---------------------------------------------------------------------------
  // Generic Helpers
  // ---------------------------------------------------------------------------

  function currentUserId() {
    return userIdInput.value.trim() || "cairo_demo_user";
  }

  function currentThreadId() {
    return threadIdInput.value.trim() || "thread-demo-1";
  }

  function readStorage(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      return fallback;
    }
  }

  function writeStorage(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      // Ignore storage quota or private-mode errors.
    }
  }

  async function readJson(res) {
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

  function isNearBottom(el) {
    return el.scrollHeight - el.scrollTop - el.clientHeight < STICK_THRESHOLD_PX;
  }

  function mutedHint(text) {
    const p = document.createElement("p");
    p.className = "muted-hint";
    p.textContent = text;
    return p;
  }

  function showToast(message, variant = "accent") {
    const toast = document.createElement("div");
    toast.className = `toast is-${variant}`;
    toast.innerHTML = variant === "error" ? ICONS.info : ICONS.check;
    const span = document.createElement("span");
    span.textContent = message;
    toast.appendChild(span);

    while (toastContainer.children.length >= 3) {
      toastContainer.firstElementChild.remove();
    }
    toastContainer.appendChild(toast);

    window.setTimeout(() => {
      toast.remove();
    }, 3200);
  }

  async function copyText(text, triggerEl) {
    let copied = false;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try {
        await navigator.clipboard.writeText(text);
        copied = true;
      } catch {
        copied = false;
      }
    }
    if (!copied) {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        copied = document.execCommand("copy");
      } catch {
        copied = false;
      }
      ta.remove();
    }

    if (copied && triggerEl) {
      const labelEl = triggerEl.querySelector(".copy-label");
      const prev = labelEl ? labelEl.textContent : null;
      if (labelEl) {
        labelEl.textContent = "Copied";
        window.setTimeout(() => {
          labelEl.textContent = prev;
        }, 1600);
      }
    } else if (copied) {
      showToast("Copied to clipboard");
    }
  }

  // ---------------------------------------------------------------------------
  // Theme Controller
  // ---------------------------------------------------------------------------

  function applyTheme(theme) {
    const next = theme === "light" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    if (themeColorMeta) {
      themeColorMeta.setAttribute("content", next === "light" ? "#ffffff" : "#090e12");
    }
    themeToggleBtn.setAttribute(
      "aria-label",
      next === "light" ? "Switch to dark mode" : "Switch to light mode"
    );
    try {
      localStorage.setItem(THEME_STORAGE_KEY, next);
    } catch {
      // Ignore storage errors.
    }
  }

  themeToggleBtn.addEventListener("click", () => {
    const current = document.documentElement.dataset.theme === "light" ? "light" : "dark";
    applyTheme(current === "light" ? "dark" : "light");
  });

  // ---------------------------------------------------------------------------
  // Popovers & Mobile View Tabs
  // ---------------------------------------------------------------------------

  const popovers = [
    { trigger: sessionTriggerBtn, panel: sessionPopover },
    { trigger: healthPill, panel: healthPopover },
  ];

  function closePopovers() {
    popovers.forEach(({ trigger, panel }) => {
      panel.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
    });
  }

  function togglePopover(trigger, panel) {
    const willOpen = panel.hidden;
    closePopovers();
    if (willOpen) {
      panel.hidden = false;
      trigger.setAttribute("aria-expanded", "true");
      if (panel === sessionPopover) {
        renderSessionHistory();
      }
    }
  }

  sessionTriggerBtn.addEventListener("click", (event) => {
    event.stopPropagation();
    togglePopover(sessionTriggerBtn, sessionPopover);
  });

  healthPill.addEventListener("click", (event) => {
    event.stopPropagation();
    togglePopover(healthPill, healthPopover);
  });

  [sessionPopover, healthPopover].forEach((panel) => {
    panel.addEventListener("click", (event) => event.stopPropagation());
  });

  document.addEventListener("click", closePopovers);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closePopovers();
      disarmClearConfirm();
    }
  });

  function setMobileView(view) {
    workspace.dataset.mobileView = view;
    mobileTabBtns.forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.view === view);
    });
    if (view === "inspector") {
      mobileActivityDot.hidden = true;
    }
  }

  mobileTabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      setMobileView(btn.dataset.view || "chat");
    });
  });

  function pulseMobileInspectorDot() {
    if (window.innerWidth <= 960 && workspace.dataset.mobileView !== "inspector") {
      mobileActivityDot.hidden = false;
    }
  }

  // ---------------------------------------------------------------------------
  // Recent Threads & Users (localStorage)
  // ---------------------------------------------------------------------------

  function recordSessionHistory(uid, tid) {
    const users = readStorage(RECENT_USERS_KEY, []);
    const nextUsers = [uid, ...users.filter((item) => item !== uid)].slice(0, MAX_RECENT_USERS);
    writeStorage(RECENT_USERS_KEY, nextUsers);

    const threads = readStorage(RECENT_THREADS_KEY, []);
    const filtered = threads.filter((item) => !(item && item.id === tid));
    const nextThreads = [
      { id: tid, userId: uid, updatedAt: Date.now() },
      ...filtered,
    ].slice(0, MAX_RECENT_THREADS);
    writeStorage(RECENT_THREADS_KEY, nextThreads);
  }

  function renderSessionHistory() {
    const activeUid = currentUserId();
    const activeTid = currentThreadId();

    const users = readStorage(RECENT_USERS_KEY, [activeUid]);
    recentUsersList.innerHTML = "";
    users.forEach((uid) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = `mini-chip ${uid === activeUid ? "is-active" : ""}`.trim();
      chip.textContent = uid;
      chip.addEventListener("click", () => {
        userIdInput.value = uid;
        updateSessionIndicators();
        refreshPreferences();
        renderSessionHistory();
      });
      recentUsersList.appendChild(chip);
    });

    const threads = readStorage(RECENT_THREADS_KEY, [
      { id: activeTid, userId: activeUid, updatedAt: Date.now() },
    ]);
    recentThreadsList.innerHTML = "";
    threads.forEach((entry) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `recent-thread-item ${entry.id === activeTid ? "is-active" : ""}`.trim();

      const tidSpan = document.createElement("span");
      tidSpan.className = "recent-thread-id";
      tidSpan.textContent = entry.id;

      const uidSpan = document.createElement("span");
      uidSpan.className = "recent-thread-user";
      uidSpan.textContent = entry.userId || activeUid;

      btn.appendChild(tidSpan);
      btn.appendChild(uidSpan);
      btn.addEventListener("click", () => {
        threadIdInput.value = entry.id;
        if (entry.userId) {
          userIdInput.value = entry.userId;
        }
        closePopovers();
        loadThreadHistory();
      });
      recentThreadsList.appendChild(btn);
    });
  }

  function updateSessionIndicators() {
    const uid = currentUserId();
    const tid = currentThreadId();
    sessionUserLabel.textContent = uid;
    sessionUserLabel.title = uid;
    sessionThreadLabel.textContent = tid;
    sessionThreadLabel.title = tid;
    prefsNamespaceEl.textContent = `("preferences", "${uid}")`;
  }

  // ---------------------------------------------------------------------------
  // Safe, Enhanced Markdown Renderer (escapeHtml before any formatting)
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

  function splitTableCells(line) {
    return line
      .trim()
      .replace(/^\|/, "")
      .replace(/\|$/, "")
      .split("|")
      .map((cell) => cell.trim());
  }

  function isTableSeparator(line) {
    return /^\s*\|?(\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$/.test(line);
  }

  function renderBlocks(text) {
    const lines = text.split("\n");
    const html = [];
    let paragraph = [];
    let list = null;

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

    for (let i = 0; i < lines.length; i += 1) {
      const line = lines[i];
      const heading = line.match(/^\s{0,3}(#{1,6})\s+(.*)$/);
      const bullet = line.match(/^\s*[-*+]\s+(.*)$/);
      const ordered = line.match(/^\s*\d+[.)]\s+(.*)$/);
      const quote = line.match(/^\s*>\s?(.*)$/);
      const hr = /^\s*([-*_])(?:\s*\1){2,}\s*$/.test(line);

      if (
        i + 1 < lines.length &&
        line.includes("|") &&
        isTableSeparator(lines[i + 1])
      ) {
        flushParagraph();
        flushList();
        const headers = splitTableCells(line);
        const rows = [];
        i += 2;
        while (i < lines.length && lines[i].includes("|") && lines[i].trim()) {
          rows.push(splitTableCells(lines[i]));
          i += 1;
        }
        i -= 1;
        const headHtml = `<tr>${headers.map((h) => `<th>${renderInline(h)}</th>`).join("")}</tr>`;
        const bodyHtml = rows
          .map(
            (row) =>
              `<tr>${headers.map((_, idx) => `<td>${renderInline(row[idx] || "")}</td>`).join("")}</tr>`
          )
          .join("");
        html.push(
          `<div class="table-wrap"><table class="md-table"><thead>${headHtml}</thead><tbody>${bodyHtml}</tbody></table></div>`
        );
      } else if (!line.trim()) {
        flushParagraph();
        flushList();
      } else if (hr) {
        flushParagraph();
        flushList();
        html.push("<hr />");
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
    const parts = text.split(/```/);
    return parts
      .map((part, index) => {
        if (index % 2 === 0) {
          return renderBlocks(part);
        }
        const newline = part.indexOf("\n");
        const lang = (newline === -1 ? part : part.slice(0, newline)).trim() || "code";
        const code = newline === -1 ? "" : part.slice(newline + 1).replace(/\n$/, "");
        return (
          `<div class="code-block-wrap">` +
          `<div class="code-block-header"><span>${escapeHtml(lang)}</span>` +
          `<button type="button" class="copy-mini-btn copy-code-btn">${ICONS.copy}<span class="copy-label">Copy</span></button></div>` +
          `<pre class="code-block"><code>${escapeHtml(code)}</code></pre></div>`
        );
      })
      .join("");
  }

  // ---------------------------------------------------------------------------
  // Chat View, Auto-Scroll & Welcome State
  // ---------------------------------------------------------------------------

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

  chatMessages.addEventListener("click", (event) => {
    const codeBtn = event.target.closest(".copy-code-btn");
    if (codeBtn) {
      const codeEl = codeBtn.closest(".code-block-wrap")?.querySelector("code");
      if (codeEl) {
        copyText(codeEl.textContent || "", codeBtn);
      }
      return;
    }

    const msgBtn = event.target.closest(".copy-msg-btn");
    if (msgBtn) {
      const msgEl = msgBtn.closest(".message-assistant");
      const raw = msgEl?.dataset.rawText || msgEl?.querySelector(".message-body")?.textContent || "";
      copyText(raw, msgBtn);
      return;
    }

    const pill = event.target.closest(".activity-pill");
    if (pill) {
      focusInspectorCard(pill.dataset.targetKind, pill.dataset.targetId);
    }
  });

  function showWelcome(contextNote = "") {
    chatMessages.innerHTML = "";
    welcomeState.hidden = false;
    if (quickStrip) {
      quickStrip.hidden = true;
    }
    if (contextNote) {
      welcomeContextNote.textContent = contextNote;
      welcomeContextNote.hidden = false;
    } else {
      welcomeContextNote.hidden = true;
      welcomeContextNote.textContent = "";
    }
    chatMessages.appendChild(welcomeState);
    stickToBottom = true;
    jumpLatestBtn.hidden = true;
  }

  function hideWelcome() {
    if (welcomeState.parentNode === chatMessages) {
      welcomeState.remove();
    }
    if (quickStrip) {
      quickStrip.hidden = false;
    }
  }

  function createMessage(role) {
    hideWelcome();
    const wrapper = document.createElement("div");
    wrapper.className = `message message-${role}`;

    if (role === "user") {
      const bubble = document.createElement("div");
      bubble.className = "message-bubble message-body";
      wrapper.appendChild(bubble);
      chatMessages.appendChild(wrapper);
      return { wrapper, body: bubble };
    }

    if (role === "system") {
      const body = document.createElement("div");
      body.className = "message-body";
      wrapper.appendChild(body);
      chatMessages.appendChild(wrapper);
      return { wrapper, body };
    }

    const avatar = document.createElement("div");
    avatar.className = "assistant-avatar";
    avatar.innerHTML = ICONS.leaf;

    const content = document.createElement("div");
    content.className = "assistant-content";

    const pills = document.createElement("div");
    pills.className = "turn-pills";

    const body = document.createElement("div");
    body.className = "message-body";

    const actions = document.createElement("div");
    actions.className = "message-actions";

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "copy-mini-btn copy-msg-btn";
    copyBtn.innerHTML = `${ICONS.copy}<span class="copy-label">Copy reply</span>`;
    actions.appendChild(copyBtn);

    content.appendChild(pills);
    content.appendChild(body);
    content.appendChild(actions);

    wrapper.appendChild(avatar);
    wrapper.appendChild(content);
    chatMessages.appendChild(wrapper);
    return { wrapper, content, pills, body };
  }

  function appendMessage(role, content) {
    const { wrapper, body } = createMessage(role);
    if (role === "assistant") {
      wrapper.dataset.rawText = content;
      body.innerHTML = renderMarkdown(content);
    } else {
      body.textContent = content;
    }
    scrollChatToBottom();
    return body;
  }

  function createStreamingReply() {
    const { wrapper, content, pills, body } = createMessage("assistant");
    wrapper.classList.add("is-streaming");

    const status = document.createElement("div");
    status.className = "message-status";
    status.innerHTML = '<span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span>';
    const statusText = document.createElement("span");
    statusText.textContent = "Thinking...";
    status.appendChild(statusText);
    content.insertBefore(status, body);

    let text = "";
    let frame = 0;
    let needsBreak = false;
    let thinkingPill = null;
    const toolPills = new Map();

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
        needsBreak = true;
        scrollChatToBottom();
      },
      markThinking(done = false) {
        if (!thinkingPill) {
          thinkingPill = document.createElement("button");
          thinkingPill.type = "button";
          thinkingPill.className = "activity-pill is-running";
          thinkingPill.dataset.targetKind = "thinking";
          thinkingPill.innerHTML = `<span class="pill-dot" aria-hidden="true"></span>${ICONS.brain}<span>Reasoning</span>`;
          pills.appendChild(thinkingPill);
        }
        if (done) {
          thinkingPill.classList.remove("is-running");
          thinkingPill.classList.add("is-done");
          const dot = thinkingPill.querySelector(".pill-dot");
          if (dot) dot.remove();
        }
      },
      upsertToolPill(trace, pending) {
        const meta = TOOL_META[trace.name] || { label: trace.name };
        let pill = toolPills.get(trace.tool_call_id);
        if (!pill) {
          pill = document.createElement("button");
          pill.type = "button";
          pill.className = "activity-pill";
          pill.dataset.targetKind = "tool";
          pill.dataset.targetId = trace.tool_call_id;
          pills.appendChild(pill);
          toolPills.set(trace.tool_call_id, pill);
        }
        pill.className = `activity-pill ${
          pending ? "is-running" : trace.status === "error" ? "is-error" : "is-done"
        }`;
        const leading = pending
          ? '<span class="pill-dot" aria-hidden="true"></span>'
          : trace.status === "error"
            ? ICONS.info
            : ICONS.check;
        pill.innerHTML = `${leading}<span></span>`;
        pill.querySelector("span:last-child").textContent = meta.label;
      },
      finish(fallbackText) {
        if (frame) {
          cancelAnimationFrame(frame);
          frame = 0;
        }
        if (!text && fallbackText) {
          text = fallbackText;
        }
        if (thinkingPill) {
          this.markThinking(true);
        }
        wrapper.classList.remove("is-streaming");
        status.remove();
        if (text) {
          wrapper.dataset.rawText = text;
          render();
        } else {
          wrapper.remove();
        }
      },
    };
  }

  // ---------------------------------------------------------------------------
  // Agent Activity: Reasoning & Collapsible Tool Cards
  // ---------------------------------------------------------------------------

  let thinkingBuffer = "";
  let thinkingFrame = 0;

  function setActivityBadge(label, stateClass = "") {
    activityStatusEl.textContent = label;
    activityStatusEl.className = `status-badge ${stateClass}`.trim();
  }

  function resetThinking() {
    if (thinkingFrame) {
      cancelAnimationFrame(thinkingFrame);
      thinkingFrame = 0;
    }
    thinkingBuffer = "";
    thinkingOutputEl.innerHTML = "";
    thinkingOutputEl.appendChild(
      mutedHint("No reasoning trace emitted for this turn.")
    );
    thinkingStatusEl.textContent = "idle";
    thinkingStatusEl.className = "status-badge";
    thinkingPreviewEl.textContent = "Optional chain-of-thought";
    thinkingCardEl.open = false;
  }

  function flushThinking() {
    thinkingFrame = 0;
    if (!thinkingBuffer) {
      return;
    }
    let stream = thinkingOutputEl.querySelector(".thinking-stream");
    if (!stream) {
      thinkingOutputEl.innerHTML = "";
      stream = document.createElement("pre");
      stream.className = "thinking-stream";
      thinkingOutputEl.appendChild(stream);
    }
    const stick = isNearBottom(stream);
    stream.appendChild(document.createTextNode(thinkingBuffer));
    const snippet = stream.textContent.trim().replace(/\s+/g, " ");
    thinkingPreviewEl.textContent = snippet.slice(-72) || "Streaming reasoning...";
    thinkingBuffer = "";
    if (stick) {
      stream.scrollTop = stream.scrollHeight;
    }
  }

  function appendThinking(text) {
    thinkingBuffer += text;
    thinkingStatusEl.textContent = "streaming";
    thinkingStatusEl.className = "status-badge is-active";
    thinkingCardEl.open = true;
    pulseMobileInspectorDot();
    if (!thinkingFrame) {
      thinkingFrame = requestAnimationFrame(flushThinking);
    }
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

  function setTraceCount() {
    const count = toolTracesEl.querySelectorAll(".trace-card").length;
    traceCountEl.textContent = `${count} call${count === 1 ? "" : "s"}`;
  }

  function makeTraceSection(title, text) {
    const wrap = document.createElement("div");

    const head = document.createElement("div");
    head.className = "trace-section-head";
    const titleSpan = document.createElement("span");
    titleSpan.textContent = title;

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "copy-mini-btn";
    copyBtn.innerHTML = `${ICONS.copy}<span class="copy-label">Copy</span>`;
    copyBtn.addEventListener("click", (event) => {
      event.stopPropagation();
      copyText(text, copyBtn);
    });

    head.appendChild(titleSpan);
    head.appendChild(copyBtn);

    const pre = document.createElement("pre");
    pre.className = "trace-block";
    pre.textContent = text;

    wrap.appendChild(head);
    wrap.appendChild(pre);
    return wrap;
  }

  function buildTraceCard(trace, pending, wasOpen = false) {
    const meta = TOOL_META[trace.name] || {
      label: trace.name,
      icon: "wrench",
      summarize: (args) => (args ? JSON.stringify(args) : "Tool call"),
    };

    const card = document.createElement("details");
    card.className = "activity-card trace-card";
    card.dataset.callId = trace.tool_call_id;
    if (wasOpen) {
      card.open = true;
    }

    const summary = document.createElement("summary");
    summary.className = "activity-card-summary";

    const iconWrap = document.createElement("span");
    iconWrap.className = "activity-icon";
    iconWrap.innerHTML = ICONS[meta.icon] || ICONS.wrench;

    const textCol = document.createElement("span");
    textCol.className = "activity-summary-text";

    const titleEl = document.createElement("span");
    titleEl.className = "activity-title";
    titleEl.textContent = meta.label;

    const previewEl = document.createElement("span");
    previewEl.className = "activity-preview";
    previewEl.textContent = meta.summarize(trace.args);

    textCol.appendChild(titleEl);
    textCol.appendChild(previewEl);

    const badge = document.createElement("span");
    const statusClass = pending
      ? "is-active"
      : trace.status === "error"
        ? "is-error"
        : "is-done";
    badge.className = `status-badge ${statusClass}`;
    badge.textContent = pending ? "running" : trace.status || "ok";

    summary.appendChild(iconWrap);
    summary.appendChild(textCol);
    summary.appendChild(badge);
    summary.insertAdjacentHTML("beforeend", ICONS.chevron);

    const body = document.createElement("div");
    body.className = "activity-card-body";
    body.appendChild(makeTraceSection("Arguments", JSON.stringify(trace.args || {}, null, 2)));
    if (!pending) {
      body.appendChild(makeTraceSection("Output", formatOutput(trace.output)));
    }

    card.appendChild(summary);
    card.appendChild(body);
    return card;
  }

  function upsertTrace(trace, pending) {
    const hint = toolTracesEl.querySelector(".muted-hint");
    if (hint) {
      hint.remove();
    }
    const existing = [...toolTracesEl.querySelectorAll(".trace-card")].find(
      (el) => el.dataset.callId === trace.tool_call_id
    );
    const wasOpen = existing ? existing.open : false;
    const card = buildTraceCard(trace, pending, wasOpen);
    if (existing) {
      existing.replaceWith(card);
    } else {
      toolTracesEl.appendChild(card);
    }
    setTraceCount();
    pulseMobileInspectorDot();
  }

  function renderToolTraces(traces, emptyText = "No tool calls were executed for this turn.") {
    toolTracesEl.innerHTML = "";
    if (!traces.length) {
      toolTracesEl.appendChild(mutedHint(emptyText));
    } else {
      traces.forEach((trace) => toolTracesEl.appendChild(buildTraceCard(trace, false, false)));
    }
    setTraceCount();
  }

  function focusInspectorCard(kind, targetId) {
    if (window.innerWidth <= 960) {
      setMobileView("inspector");
    }
    const card =
      kind === "thinking"
        ? thinkingCardEl
        : [...toolTracesEl.querySelectorAll(".trace-card")].find(
            (el) => el.dataset.callId === targetId
          );
    if (!card) {
      return;
    }
    card.open = true;
    card.scrollIntoView({ behavior: "smooth", block: "nearest" });
    card.classList.remove("is-highlighted");
    void card.offsetWidth;
    card.classList.add("is-highlighted");
    window.setTimeout(() => card.classList.remove("is-highlighted"), 1600);
  }

  // ---------------------------------------------------------------------------
  // Long-Term Memory (MongoDBStore) & 2-Step Inline Clear Confirmation
  // ---------------------------------------------------------------------------

  function disarmClearConfirm() {
    if (clearArmedTimer) {
      window.clearTimeout(clearArmedTimer);
      clearArmedTimer = 0;
    }
    clearPrefsBtn.classList.remove("is-armed");
    clearPrefsBtn.textContent = "Clear";
    cancelClearBtn.hidden = true;
  }

  function renderPreferences(preferences, { highlightChanges = false } = {}) {
    const uid = currentUserId();
    const previous = knownPrefsByUser.get(uid) || new Map();
    const nextSnapshot = new Map();

    preferencesListEl.innerHTML = "";
    updateSessionIndicators();
    prefsCountEl.textContent = String(preferences.length);
    clearPrefsBtn.disabled = preferences.length === 0;
    if (preferences.length === 0) {
      disarmClearConfirm();
    }

    if (!preferences.length) {
      knownPrefsByUser.set(uid, nextSnapshot);
      preferencesListEl.appendChild(
        mutedHint("No long-term preferences saved for this user yet.")
      );
      return;
    }

    let addedOrChanged = false;
    preferences.forEach((pref) => {
      nextSnapshot.set(pref.key, pref.value);
      const isNew = highlightChanges && previous.get(pref.key) !== pref.value;
      if (isNew) {
        addedOrChanged = true;
      }

      const card = document.createElement("div");
      card.className = `pref-card ${isNew ? "is-new" : ""}`.trim();

      const header = document.createElement("div");
      header.className = "pref-header";

      const keyGroup = document.createElement("div");
      keyGroup.className = "pref-key-group";

      const keyEl = document.createElement("span");
      keyEl.className = "pref-key";
      keyEl.textContent = pref.key;

      const catEl = document.createElement("span");
      catEl.className = "pref-cat";
      catEl.textContent = pref.category || "general";

      keyGroup.appendChild(keyEl);
      keyGroup.appendChild(catEl);

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "pref-del-btn";
      delBtn.innerHTML = ICONS.trash;
      delBtn.setAttribute("aria-label", `Delete preference ${pref.key}`);
      delBtn.title = `Delete ${pref.key}`;
      delBtn.addEventListener("click", () => deletePreference(pref.key));

      header.appendChild(keyGroup);
      header.appendChild(delBtn);

      const valueEl = document.createElement("p");
      valueEl.className = "pref-value";
      valueEl.textContent = pref.value;

      card.appendChild(header);
      card.appendChild(valueEl);
      preferencesListEl.appendChild(card);
    });

    knownPrefsByUser.set(uid, nextSnapshot);
    if (addedOrChanged) {
      pulseMobileInspectorDot();
    }
  }

  // ---------------------------------------------------------------------------
  // API Calls
  // ---------------------------------------------------------------------------

  async function fetchHealth() {
    try {
      const res = await fetch("/api/health");
      const data = await res.json();
      if (data.status === "ok") {
        healthPill.className = "health-pill health-ok";
        healthLabel.textContent = `Online (${data.mode})`;
      } else {
        healthPill.className = "health-pill health-degraded";
        healthLabel.textContent = "Degraded";
      }
      const docs =
        data.document_count !== null && data.document_count !== undefined
          ? `${data.document_count} docs`
          : "n/a";
      diagModeEl.textContent = data.mode || "--";
      diagChatModelEl.textContent = data.chat_model || "--";
      diagEmbedModelEl.textContent = data.embedding_model || "--";
      diagCollectionEl.textContent = `${data.database}.${data.vector_collection}`;
      diagDocsEl.textContent = docs;
      diagIndexEl.textContent = data.vector_index || "--";
      statusDetails.textContent =
        data.detail ||
        `Ready: ${data.database}.${data.vector_collection} (${docs}) via ${data.vector_index}`;
    } catch (err) {
      healthPill.className = "health-pill health-degraded";
      healthLabel.textContent = "Offline";
      diagModeEl.textContent = "offline";
      statusDetails.textContent = `Failed to reach /api/health: ${err.message}`;
    }
  }

  async function refreshPreferences(options = {}) {
    const uid = currentUserId();
    updateSessionIndicators();
    try {
      const res = await fetch(`/api/users/${encodeURIComponent(uid)}/preferences`);
      if (!res.ok) {
        return;
      }
      const data = await res.json();
      renderPreferences(data.preferences || [], options);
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
        showToast(`Could not delete: ${errorDetail(res, data)}`, "error");
        return;
      }
      disarmClearConfirm();
      renderPreferences(data.preferences || []);
      showToast(key ? `Removed "${key}"` : `Cleared all preferences for ${uid}`);
    } catch (err) {
      showToast(`Network error: ${err.message}`, "error");
    }
  }

  async function loadThreadHistory() {
    const tid = currentThreadId();
    const uid = currentUserId();
    updateSessionIndicators();
    recordSessionHistory(uid, tid);

    let res;
    let data;
    try {
      res = await fetch(`/api/threads/${encodeURIComponent(tid)}`);
      data = await readJson(res);
    } catch (err) {
      showWelcome(`Could not load thread "${tid}": ${err.message}`);
      return;
    }
    if (!res.ok || !data) {
      showWelcome(`Could not load thread "${tid}": ${errorDetail(res, data)}`);
      return;
    }

    const visibleMessages = (data.messages || []).filter(
      (msg) => (msg.role === "user" || msg.role === "assistant") && msg.content
    );
    if (!visibleMessages.length) {
      showWelcome(`Thread "${tid}" has no saved messages yet.`);
    } else {
      chatMessages.innerHTML = "";
      visibleMessages.forEach((msg) => appendMessage(msg.role, msg.content));
      scrollChatToBottom(true);
    }
    resetThinking();
    setActivityBadge("Loaded", "is-done");
    renderToolTraces(data.tool_calls || []);
    await refreshPreferences();
  }

  async function* readSseEvents(res) {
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
            // Skip malformed SSE frames rather than breaking the turn.
          }
        }
      }
    }
  }

  // ---------------------------------------------------------------------------
  // Sending & Streaming
  // ---------------------------------------------------------------------------

  function setBusy(value) {
    busy = value;
    sendBtn.disabled = value;
    sendBtn.hidden = value;
    stopBtn.hidden = !value;
    chatForm.classList.toggle("is-busy", value);
    promptChips.forEach((chip) => {
      chip.disabled = value;
    });
  }

  function markStepCompleted(stepId) {
    if (!stepId) return;
    completedSteps.add(stepId);
    promptChips.forEach((chip) => {
      if (chip.dataset.step === stepId) {
        chip.classList.add("is-done");
      }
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
    recordSessionHistory(uid, tid);
    appendMessage("user", message);
    scrollChatToBottom(true);

    activeAbortController = new AbortController();
    setBusy(true);
    resetThinking();
    setActivityBadge("Running", "is-active");
    renderToolTraces([], "Waiting for tool calls...");

    const reply = createStreamingReply();
    let finished = false;

    try {
      const res = await fetch("/api/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
        body: JSON.stringify({ user_id: uid, thread_id: tid, message }),
        signal: activeAbortController.signal,
      });
      if (!res.ok) {
        reply.finish();
        finished = true;
        setActivityBadge("Error", "is-error");
        appendMessage("system", `Error: ${errorDetail(res, await readJson(res))}`);
        return true;
      }

      let sawThinking = false;
      for await (const event of readSseEvents(res)) {
        if (event.type === "thinking") {
          sawThinking = true;
          appendThinking(event.content);
          reply.markThinking(false);
          if (!reply.text) {
            reply.setStatus("Reasoning...");
          }
        } else if (event.type === "token") {
          if (sawThinking) {
            reply.markThinking(true);
          }
          reply.append(event.content);
        } else if (event.type === "tool_call") {
          upsertTrace(event.tool_call, true);
          reply.upsertToolPill(event.tool_call, true);
          const meta = TOOL_META[event.tool_call.name];
          reply.setStatus(`Running ${meta ? meta.label : event.tool_call.name}...`);
        } else if (event.type === "tool_result") {
          upsertTrace(event.tool_call, false);
          reply.upsertToolPill(event.tool_call, false);
          reply.setStatus("Synthesizing response...");
        } else if (event.type === "error") {
          reply.finish();
          finished = true;
          setActivityBadge("Error", "is-error");
          appendMessage("system", `Error: ${event.detail}`);
        } else if (event.type === "done") {
          reply.finish(event.reply || "(empty response)");
          finished = true;
          if (thinkingFrame) {
            cancelAnimationFrame(thinkingFrame);
            flushThinking();
          }
          thinkingStatusEl.textContent = sawThinking ? "done" : "idle";
          thinkingStatusEl.className = `status-badge ${sawThinking ? "is-done" : ""}`.trim();
          setActivityBadge("Complete", "is-done");
          renderToolTraces(event.tool_calls || []);
          renderPreferences(event.preferences || [], { highlightChanges: true });
        }
      }
      if (!finished) {
        reply.finish();
        finished = true;
        setActivityBadge("Complete", "is-done");
      }
    } catch (err) {
      if (err && err.name === "AbortError") {
        if (!finished) {
          reply.finish();
        }
        setActivityBadge("Stopped");
        showToast("Generation stopped");
      } else {
        if (!finished) {
          reply.finish();
        }
        setActivityBadge("Error", "is-error");
        appendMessage("system", `Network error: ${err.message}`);
      }
    } finally {
      activeAbortController = null;
      setBusy(false);
    }
    return true;
  }

  stopBtn.addEventListener("click", () => {
    if (activeAbortController) {
      activeAbortController.abort();
    }
  });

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
  // Session & Memory Controls
  // ---------------------------------------------------------------------------

  loadThreadBtn.addEventListener("click", () => {
    closePopovers();
    loadThreadHistory();
  });

  newThreadBtn.addEventListener("click", () => {
    if (busy && activeAbortController) {
      activeAbortController.abort();
    }
    threadCounter += 1;
    const suffix = Math.random().toString(36).slice(2, 6);
    const nextTid = `thread-demo-${threadCounter}-${suffix}`;
    threadIdInput.value = nextTid;
    const uid = currentUserId();
    updateSessionIndicators();
    recordSessionHistory(uid, nextTid);

    showWelcome(
      `Fresh MongoDBSaver thread "${nextTid}" started — user "${uid}" and MongoDBStore long-term memory stay active.`
    );
    resetThinking();
    setActivityBadge("Idle");
    renderToolTraces([], "Tool calls for the active turn appear here.");
    refreshPreferences();
    showToast("New thread started (long-term memory kept)");
  });

  refreshPrefsBtn.addEventListener("click", () => {
    refreshPreferences();
    showToast("Preferences refreshed");
  });

  clearPrefsBtn.addEventListener("click", () => {
    if (clearPrefsBtn.disabled) {
      return;
    }
    if (!clearPrefsBtn.classList.contains("is-armed")) {
      clearPrefsBtn.classList.add("is-armed");
      clearPrefsBtn.textContent = "Confirm?";
      cancelClearBtn.hidden = false;
      clearArmedTimer = window.setTimeout(disarmClearConfirm, 5000);
      return;
    }
    deletePreference(null);
  });

  cancelClearBtn.addEventListener("click", disarmClearConfirm);

  userIdInput.addEventListener("change", () => {
    const uid = currentUserId();
    updateSessionIndicators();
    recordSessionHistory(uid, currentThreadId());
    refreshPreferences();
    renderSessionHistory();
  });

  threadIdInput.addEventListener("change", () => {
    updateSessionIndicators();
    recordSessionHistory(currentUserId(), currentThreadId());
    renderSessionHistory();
  });

  promptChips.forEach((button) => {
    button.addEventListener("click", () => {
      const prompt = button.getAttribute("data-prompt");
      if (prompt && !busy) {
        markStepCompleted(button.dataset.step);
        sendMessage(prompt);
      }
    });
  });

  // ---------------------------------------------------------------------------
  // Init
  // ---------------------------------------------------------------------------

  applyTheme(document.documentElement.dataset.theme || "dark");
  updateSessionIndicators();
  recordSessionHistory(currentUserId(), currentThreadId());
  autoGrowInput();
  fetchHealth();
  refreshPreferences();
})();

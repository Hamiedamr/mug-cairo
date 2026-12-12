# MOD-07: Live Demo Frontend

| Field | Value |
| --- | --- |
| ID | MOD-07 |
| Package / Path | `static/` |
| Specs | [SPEC-04](../specs/SPEC-04-fastapi-and-demo-ui.md) |
| User Stories | [US-03](../user-stories/US-03-search-knowledge-base-semantically.md) to [US-06](../user-stories/US-06-stream-live-agent-demo-ui.md) |
| Dependencies | [MOD-06](MOD-06-fastapi-backend.md) (serves the files and the API) |
| Verification | `test_static_frontend_and_health_routes` in [test_api.py](../../tests/test_api.py) |

## Responsibility

Zero-dependency HTML, CSS, and JavaScript UI with separate panels for conversation, model thinking, live tool traces, and long-term memory.

## File: [static/index.html](../../static/index.html)

**Purpose**: Page structure.

| Region | Key ids | Role |
| --- | --- | --- |
| Top bar | `health-pill` | Backend status |
| Controls | `user-id-input`, `thread-id-input`, `load-thread-btn`, `new-thread-btn` | Session controls (New Thread keeps the user) |
| Quick prompts | four `.prompt-chip` buttons | 1 Save Preference, 2 Search Knowledge Base, 3 Personalized Recommendation, 4 Verify Cross-Thread Memory |
| Chat panel | `chat-messages`, `jump-latest-btn`, `chat-form`, `message-input`, `send-btn` | Conversation and composer |
| Inspectors | `thinking-output`, `thinking-status`, `tool-traces`, `trace-count`, `preferences-list`, `prefs-namespace`, `refresh-prefs-btn`, `clear-prefs-btn` | Thinking, tool traces, long-term memory |
| Footer | `status-details` | Models, database, document count |

## File: [static/app.js](../../static/app.js)

**Purpose**: Client logic in a single IIFE.

| Area | Behavior |
| --- | --- |
| Markdown | `escapeHtml` runs before formatting; supports code spans and fences, bold, italic, `http(s)` links, headings, lists, quotes |
| Chat view | auto-scroll with a stick-to-bottom threshold and a jump-to-latest button; streaming bubble re-rendered at most once per animation frame |
| SSE | `readSseEvents` parses `data: {json}` frames and skips malformed ones |
| `sendMessage` | POSTs to `/api/chat/stream`; handles `thinking`, `token`, `tool_call`, `tool_result`, `error`, `done`; locks sending while busy (`setBusy`) |
| Thinking panel | rAF-batched reasoning text with an idle, thinking, done status |
| Tool traces | cards upserted by `tool_call_id`, running then success or error, with a call count |
| Preferences | `GET` and `DELETE` on `/api/users/{id}/preferences`, per-key delete and confirmed clear-all |
| Threads | `Load Thread` calls `/api/threads/{id}`; `New Thread` generates `thread-demo-<n>-<rand>` and keeps the user |
| Health | `/api/health` fills the pill and footer |

## File: [static/styles.css](../../static/styles.css)

**Purpose**: MongoDB-themed dark design system.

- CSS variables in `:root` (`--bg-page`, `--accent: #00ed64`, and others).
- On desktop the body fills the viewport and only inner panels scroll.
- Sections: top bar, controls and prompts, workspace panels, chat messages and markdown, composer, inspectors, buttons, status bar, animations.
- `prefers-reduced-motion` disables animation.
- Breakpoints: short desktop (`min-width: 961px` and `max-height: 760px`), `max-width: 960px` (stacked panels), `640px` (phones), `380px`.

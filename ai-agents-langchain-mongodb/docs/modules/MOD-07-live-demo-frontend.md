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

Zero-dependency HTML, CSS, and JavaScript UI with a slim top header, dual Dark/Light themes, Session & Health popovers, a spacious chat canvas with guided demo steps, and a 2-zone inspector for Agent Activity (reasoning + collapsible tool traces) and pinned Long-Term Memory (`MongoDBStore`).

## File: [static/index.html](../../static/index.html)

**Purpose**: Page structure and inline SVG iconography.

| Region | Key ids | Role |
| --- | --- | --- |
| Top bar | `session-trigger-btn`, `session-popover`, `new-thread-btn`, `health-pill`, `health-popover`, `theme-toggle-btn` | Session controls, recent thread switcher, New Thread (Keep User), diagnostics popover, and theme toggle |
| Session popover | `user-id-input`, `recent-users-list`, `thread-id-input`, `load-thread-btn`, `recent-threads-list` | Edit User/Thread IDs, load thread checkpoints, or 1-click switch recent threads |
| Mobile switcher | `workspace`, `mobile-activity-dot` | Segmented `Chat` / `Inspector` tabs below `960px` |
| Chat panel | `chat-messages`, `welcome-state`, `jump-latest-btn`, `quick-strip`, `chat-form`, `message-input`, `send-btn`, `stop-btn` | Welcome hero with 4 guided demo cards, streaming conversation, inline activity pills, compact quick-step strip, and composer |
| Agent Activity | `activity-status`, `trace-count`, `thinking-card`, `thinking-output`, `thinking-status`, `tool-traces` | Collapsible Model Reasoning card and collapsible Tool Call cards |
| Long-Term Memory | `preferences-list`, `prefs-namespace`, `prefs-count`, `refresh-prefs-btn`, `clear-prefs-btn`, `cancel-clear-btn` | Pinned `MongoDBStore` view with per-key delete and 2-step inline Clear confirmation |
| Toasts | `toast-container` | Non-blocking status notifications |

## File: [static/app.js](../../static/app.js)

**Purpose**: Client logic in a single IIFE.

| Area | Behavior |
| --- | --- |
| Theme & Popovers | Persistent Dark/Light toggle (`localStorage`), single-open popover management with outside-click and `Escape` dismissal |
| Session History | Stores recent users and threads in `localStorage` so the presenter can jump back to earlier threads in one click |
| Markdown | `escapeHtml` runs before formatting; supports code fences with language header + Copy, inline code, bold, italic, `http(s)` links, headings, lists, quotes, horizontal rules, and GFM tables |
| Chat view | Auto-scroll with stick-to-bottom threshold, jump-to-latest button, rAF-batched streaming markdown, inline clickable activity pills, and reply copy button |
| SSE & Stop | `readSseEvents` parses `data: {json}` frames; `sendMessage` POSTs to `/api/chat/stream` with an `AbortController` wired to `stop-btn` |
| Agent Activity | Auto-expands `thinking-card` when reasoning tokens stream; upserts collapsible tool cards with friendly labels, 1-line arg summaries, and copyable JSON Args/Output |
| Preferences | `GET` and `DELETE` on `/api/users/{id}/preferences`, highlights newly added/changed keys after a turn, and uses a 2-step inline Clear confirmation |
| Health | `/api/health` populates `health-pill` and the structured diagnostics popover |

## File: [static/styles.css](../../static/styles.css)

**Purpose**: Dual-theme MongoDB design system (`dark` obsidian-slate default + `[data-theme="light"]` high-contrast projector mode).

- CSS variables in `:root` and `[data-theme="light"]` (`--accent`, surface tokens, hairline borders, shadows).
- Locked `100dvh` 2-column grid on desktop (`1.55fr` Chat / `1fr` Inspector) with independent inner panel scrolling.
- `prefers-reduced-motion` disables animation.
- Breakpoints: `max-width: 1120px` (compact header), `min-width: 961px` and `max-height: 760px` (short projector height), `max-width: 960px` (`Chat` / `Inspector` tab switcher), and `max-width: 640px` (mobile layout with `16px` inputs).

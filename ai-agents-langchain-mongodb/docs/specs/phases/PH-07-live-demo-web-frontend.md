# PH-07: Live Demo Web Frontend

Parent: [SPEC-04](../SPEC-04-fastapi-and-demo-ui.md) | Status: [x] Complete | Stories: [US-03](../../user-stories/US-03-search-knowledge-base-semantically.md) to [US-06](../../user-stories/US-06-stream-live-agent-demo-ui.md)

## Goal

A dependency-free browser UI that makes agent reasoning, tools, and memory visible.

### [x] TASK-07.1: HTML layout

- **Modules**: [MOD-07](../../modules/MOD-07-live-demo-frontend.md)
- **Files**: [index.html](../../../static/index.html)
- **Implementation**: header with health pill, user and thread controls, four quick prompts, chat panel, and Thinking, Tool-Call Traces, Long-Term Memory panels, status footer.
- **Acceptance**: required ids exist for the script.
- **Tests**: `test_static_frontend_and_health_routes` checks key strings.

### [x] TASK-07.2: JavaScript client

- **Modules**: [MOD-07](../../modules/MOD-07-live-demo-frontend.md)
- **Files**: [app.js](../../../static/app.js)
- **Implementation**: SSE parser, per-frame streaming render, escape-first markdown renderer, thinking and trace panels, preference and thread operations, busy-state locking.
- **Acceptance**: HTML is escaped before formatting; malformed SSE frames are skipped; no overlapping turns.
- **Tests**: `test_static_frontend_and_health_routes` confirms `/api/chat/stream` is referenced; behavior verified manually.

### [x] TASK-07.3: Styling

- **Modules**: [MOD-07](../../modules/MOD-07-live-demo-frontend.md)
- **Files**: [styles.css](../../../static/styles.css)
- **Implementation**: MongoDB dark theme variables, viewport-locked desktop layout, animations disabled under `prefers-reduced-motion`, breakpoints at 960px, 640px, 380px.
- **Acceptance**: usable on desktop, tablet, and phone widths.
- **Tests**: `test_static_frontend_and_health_routes` checks for `--accent`.

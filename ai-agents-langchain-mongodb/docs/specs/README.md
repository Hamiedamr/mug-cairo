# Specs, Phases, and Tasks

Part of the Delivery View: Specs -> Phases -> Tasks. Back to [docs hub](../README.md). All items are as-built and `[x] Complete`.

| Spec | Phase | Tasks |
| --- | --- | --- |
| [SPEC-01 Core Config and Providers](SPEC-01-core-config-and-providers.md) | [PH-01 Foundation](phases/PH-01-foundation-config-and-providers.md) | 01.1 Settings, 01.2 Contracts, 01.3 Provider factories |
| [SPEC-02 Dataset and Atlas Vector Search](SPEC-02-dataset-and-atlas-vector-search.md) | [PH-02 Loaders and Vector Store](phases/PH-02-dataset-loaders-and-vector-store.md) | 02.1 Loader, 02.2 Store factories, 02.3 Index drift and safe ingest |
| | [PH-03 Atlas CLI Scripts](phases/PH-03-atlas-cli-scripts.md) | 03.1 Index script, 03.2 Ingest script |
| [SPEC-03 Agent and Dual-Layer Memory](SPEC-03-agent-and-dual-layer-memory.md) | [PH-04 Memory, Tools, Middleware](phases/PH-04-memory-tools-and-middleware.md) | 04.1 Memory, 04.2 Prompt, 04.3 Tools, 04.4 Middleware |
| | [PH-05 Graph, Studio, Streaming](phases/PH-05-agent-graph-studio-and-streaming.md) | 05.1 Agent factory, 05.2 Studio graph, 05.3 Streaming |
| [SPEC-04 FastAPI and Demo UI](SPEC-04-fastapi-and-demo-ui.md) | [PH-06 Backend and Lifespan](phases/PH-06-fastapi-backend-and-lifespan.md) | 06.1 Lifespan, 06.2 Endpoints, 06.3 Static and launcher |
| | [PH-07 Web Frontend](phases/PH-07-live-demo-web-frontend.md) | 07.1 HTML, 07.2 JavaScript, 07.3 CSS |
| [SPEC-05 Security and Hardening](SPEC-05-security-and-hardening.md) | [PH-08 Security and Hardening](phases/PH-08-security-concurrency-and-hardening.md) | 08.1 Admin guard, 08.2 Path allowlist, 08.3 Thread locks, 08.4 Error hygiene |

Phase order is a logical build order: each phase depends only on earlier ones.

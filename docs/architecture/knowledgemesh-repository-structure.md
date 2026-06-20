# KnowledgeMesh Production Repository Structure

**Role:** Principal Software Architect

**Purpose:** Define a production-ready repository layout for KnowledgeMesh using Next.js 15, React 19, TypeScript, FastAPI, Python 3.13, LangGraph, Elasticsearch, and Docker.

**Architecture style:** Hexagonal Architecture, Clean Architecture, Domain Driven Design.

**Note:** This document defines structure only. It does not generate implementation code.

---

## Repository Overview

KnowledgeMesh should use a monorepo so frontend, backend services, shared contracts, infrastructure, tests, and documentation evolve together with clear ownership boundaries.

```text
knowledgemesh/
  apps/
  services/
  packages/
  connectors/
  infra/
  observability/
  tests/
  docs/
  scripts/
  tools/
  .github/
  .env.example
  docker-compose.yml
  README.md
```

### Folder Purposes

| Folder | Purpose |
|---|---|
| `apps/` | User-facing applications, including the Next.js web app and optional API gateway/BFF. |
| `services/` | Independently deployable backend services implemented with FastAPI and Clean Architecture. |
| `packages/` | Shared internal libraries, schemas, UI primitives, contracts, and cross-cutting utilities. |
| `connectors/` | Source-system connector implementations and connector SDK abstractions. |
| `infra/` | Docker, Kubernetes, Helm, Terraform, Elasticsearch, and deployment assets. |
| `observability/` | OpenTelemetry, Prometheus, Grafana, logging, and tracing configuration. |
| `tests/` | Cross-service integration, contract, security, and end-to-end tests. |
| `docs/` | Architecture, ADRs, runbooks, API docs, and operating procedures. |
| `scripts/` | Developer, CI, migration, indexing, and operational scripts. |
| `tools/` | Internal developer tooling, code generation, test utilities, and local automation. |
| `.github/` | GitHub Actions workflows, issue templates, and pull request templates. |

---

## Complete Repository Structure

```text
knowledgemesh/
  apps/
    web/
      app/
        (auth)/
        (dashboard)/
        admin/
        chat/
        search/
        sources/
        repositories/
        observability/
        api/
        layout.tsx
        page.tsx
      components/
        common/
        layout/
        navigation/
        feedback/
        forms/
        data-display/
        chat/
        search/
        sources/
        repositories/
        agents/
        audit/
      features/
        auth/
        chat/
        search/
        ingestion/
        repositories/
        agents/
        admin/
        audit/
      lib/
        api/
        auth/
        config/
        telemetry/
        validation/
        utils/
      hooks/
      styles/
      public/
      tests/
        unit/
        component/
        e2e/
      package.json
      tsconfig.json
      next.config.ts
      tailwind.config.ts

    api-gateway/
      src/
        domain/
        application/
        ports/
        adapters/
          http/
          auth/
          telemetry/
        infrastructure/
        main.py
      tests/

  services/
    auth-service/
      src/
        domain/
          entities/
          value_objects/
          services/
          events/
        application/
          commands/
          queries/
          use_cases/
          dto/
        ports/
          inbound/
          outbound/
        adapters/
          api/
          persistence/
          identity_provider/
          events/
        infrastructure/
          config/
          database/
          security/
          telemetry/
        main.py
      tests/
        unit/
        integration/
        contract/

    metadata-service/
      src/
        domain/
          entities/
          value_objects/
          repositories/
          services/
          events/
        application/
          commands/
          queries/
          use_cases/
          dto/
        ports/
          inbound/
          outbound/
        adapters/
          api/
          persistence/
          events/
        infrastructure/
          config/
          database/
          telemetry/
        main.py
      tests/
        unit/
        integration/
        contract/

    ingestion-service/
      src/
        domain/
          entities/
          value_objects/
          services/
          events/
          policies/
        application/
          commands/
          queries/
          use_cases/
          pipelines/
          dto/
        ports/
          inbound/
          outbound/
        adapters/
          api/
          persistence/
          object_storage/
          parsers/
          chunkers/
          embeddings/
          search_index/
          events/
        infrastructure/
          config/
          database/
          queue/
          telemetry/
          workers/
        main.py
      tests/
        unit/
        integration/
        contract/
        fixtures/

    retrieval-service/
      src/
        domain/
          entities/
          value_objects/
          services/
          ranking/
          policies/
        application/
          commands/
          queries/
          use_cases/
          dto/
        ports/
          inbound/
          outbound/
        adapters/
          api/
          elasticsearch/
          rerankers/
          compressors/
          metadata/
          embeddings/
          events/
        infrastructure/
          config/
          telemetry/
          cache/
        main.py
      tests/
        unit/
        integration/
        contract/
        evaluation/

    agent-service/
      src/
        domain/
          entities/
          value_objects/
          services/
          policies/
          events/
        application/
          graphs/
          nodes/
          tools/
          checkpoints/
          commands/
          queries/
          use_cases/
          dto/
        ports/
          inbound/
          outbound/
        adapters/
          api/
          langgraph/
          llm/
          retrieval/
          code_intelligence/
          persistence/
          events/
        infrastructure/
          config/
          database/
          telemetry/
          workers/
        main.py
      tests/
        unit/
        integration/
        contract/
        graph/

    chat-service/
      src/
        domain/
          entities/
          value_objects/
          services/
          events/
        application/
          commands/
          queries/
          use_cases/
          dto/
        ports/
          inbound/
          outbound/
        adapters/
          api/
          persistence/
          agent_client/
          llm/
          events/
        infrastructure/
          config/
          database/
          telemetry/
        main.py
      tests/
        unit/
        integration/
        contract/

    code-intelligence-service/
      src/
        domain/
          entities/
          value_objects/
          symbols/
          graphs/
          services/
          events/
        application/
          commands/
          queries/
          use_cases/
          parsers/
          analyzers/
          dto/
        ports/
          inbound/
          outbound/
        adapters/
          api/
          persistence/
          git/
          tree_sitter/
          elasticsearch/
          embeddings/
          events/
        infrastructure/
          config/
          database/
          filesystem/
          telemetry/
          workers/
        main.py
      tests/
        unit/
        integration/
        contract/
        fixtures/

    administration-service/
      src/
        domain/
        application/
        ports/
        adapters/
        infrastructure/
        main.py
      tests/

  connectors/
    connector-sdk/
      src/
        domain/
        ports/
        adapters/
        auth/
        rate_limits/
        pagination/
        errors/
      tests/
    gitlab/
      src/
        client/
        mappers/
        sync/
        webhooks/
        auth/
      tests/
    confluence/
      src/
        client/
        mappers/
        sync/
        auth/
      tests/
    local_repository/
      src/
        scanner/
        filters/
        mappers/
      tests/
    filesystem/
      src/
        readers/
        watchers/
        mappers/
      tests/
    sharepoint/
      README.md
    jira/
      README.md

  packages/
    contracts/
      openapi/
        auth-service.yaml
        metadata-service.yaml
        ingestion-service.yaml
        retrieval-service.yaml
        agent-service.yaml
        chat-service.yaml
        code-intelligence-service.yaml
      asyncapi/
        ingestion-events.yaml
        agent-events.yaml
        audit-events.yaml
      schemas/
        json/
        python/
        typescript/
    python-common/
      knowledgemesh_common/
        config/
        database/
        errors/
        events/
        logging/
        security/
        telemetry/
        testing/
      tests/
    ui/
      src/
        components/
        tokens/
        hooks/
        utils/
      tests/
    typescript-client/
      src/
        generated/
        runtime/
      tests/
    security/
      policies/
      rbac/
      jwt/
      audit/
    telemetry/
      python/
      typescript/

  infra/
    docker/
      api/
      web/
      worker/
      elasticsearch/
      postgres/
      otel-collector/
    compose/
      docker-compose.yml
      docker-compose.observability.yml
      docker-compose.dev.yml
      docker-compose.test.yml
    kubernetes/
      base/
      overlays/
        dev/
        staging/
        prod/
    helm/
      knowledgemesh/
        Chart.yaml
        values.yaml
        values-dev.yaml
        values-staging.yaml
        values-prod.yaml
        templates/
    terraform/
      modules/
      environments/
        dev/
        staging/
        prod/
    elasticsearch/
      index-templates/
      ingest-pipelines/
      aliases/
      scripts/
    postgres/
      migrations/
      seeds/

  observability/
    opentelemetry/
      collector-config.yaml
      sampling.yaml
    prometheus/
      prometheus.yml
      rules/
      alerts/
    grafana/
      dashboards/
      provisioning/
    logging/
      fluent-bit/
      log-format.md
    tracing/
      trace-conventions.md
    slo/
      service-level-objectives.md

  tests/
    contract/
    integration/
    e2e/
    security/
    performance/
    retrieval-evaluation/
    fixtures/
      documents/
      repositories/
      users/
      tenants/

  docs/
    architecture/
    adr/
    api/
    runbooks/
    security/
    operations/
    developer-guide/

  scripts/
    dev/
    ci/
    db/
    elasticsearch/
    ingestion/
    release/
    observability/

  tools/
    codegen/
    testdata/
    load-testing/
    local-env/

  .github/
    workflows/
      pull-request.yml
      main.yml
      release.yml
      security.yml
    ISSUE_TEMPLATE/
    pull_request_template.md

  .env.example
  .gitignore
  docker-compose.yml
  pyproject.toml
  package.json
  README.md
```

---

## Frontend Structure

### `apps/web/`

Purpose: Main enterprise web application built with Next.js 15, React 19, TypeScript, Tailwind CSS, and shadcn/ui.

| Folder | Purpose |
|---|---|
| `app/` | Next.js App Router routes, layouts, route groups, and page-level composition. |
| `app/(auth)/` | Login, callback, logout, and session-related routes. |
| `app/(dashboard)/` | Authenticated dashboard routes and shared dashboard layout. |
| `app/admin/` | Tenant, user, role, source, and policy administration screens. |
| `app/chat/` | Enterprise RAG and agentic chat experience. |
| `app/search/` | Knowledge search interface with filters, citations, and previews. |
| `app/sources/` | Knowledge source registration and ingestion job management. |
| `app/repositories/` | GitLab and local repository management. |
| `app/observability/` | Agent traces, ingestion status, health checks, and audit views. |
| `components/` | Reusable UI components organized by interface area. |
| `features/` | Feature-oriented frontend modules containing state, API calls, and UI composition. |
| `lib/api/` | API client wrappers generated from OpenAPI or manually maintained runtime clients. |
| `lib/auth/` | Auth session helpers, token handling, and route protection utilities. |
| `lib/config/` | Runtime-safe frontend configuration access. |
| `lib/telemetry/` | Browser telemetry, analytics hooks, and trace propagation helpers. |
| `lib/validation/` | Zod or TypeScript validation schemas for forms and client-side input. |
| `hooks/` | Shared React hooks. |
| `styles/` | Global styles and Tailwind layer customizations. |
| `public/` | Static frontend assets. |
| `tests/` | Unit, component, and Playwright tests for the frontend. |

Frontend design guidance:

- The first screen should be the working application shell, not a marketing landing page.
- Primary workflows are search, chat, ingestion, repositories, admin, and observability.
- Chat responses must show citations and agent trace access.
- Admin workflows must expose source status, ingestion failures, and audit records.

---

## Backend Structure

Each backend service follows the same Clean Architecture layout:

```text
src/
  domain/
  application/
  ports/
  adapters/
  infrastructure/
  main.py
tests/
```

| Folder | Purpose |
|---|---|
| `domain/` | Enterprise business concepts independent of FastAPI, SQLAlchemy, Elasticsearch, LangGraph, or external systems. |
| `application/` | Use cases, commands, queries, application services, DTOs, and transaction orchestration. |
| `ports/inbound/` | Interfaces exposed to callers, such as service use case contracts. |
| `ports/outbound/` | Interfaces required by the domain/application, such as repositories, LLMs, search, object storage, and events. |
| `adapters/` | Concrete implementations for HTTP APIs, persistence, Elasticsearch, LangGraph, GitLab, object storage, and messaging. |
| `infrastructure/` | Framework wiring, settings, database sessions, telemetry, workers, and runtime configuration. |
| `main.py` | FastAPI application entrypoint for the service. |
| `tests/` | Unit, integration, contract, and service-specific tests. |

### DDD Mapping

| DDD Concept | Repository Location |
|---|---|
| Entity | `domain/entities/` |
| Value Object | `domain/value_objects/` |
| Aggregate Policy | `domain/policies/` |
| Domain Service | `domain/services/` |
| Domain Event | `domain/events/` |
| Use Case | `application/use_cases/` |
| Command | `application/commands/` |
| Query | `application/queries/` |
| Repository Interface | `ports/outbound/` |
| Repository Implementation | `adapters/persistence/` |
| API Controller | `adapters/api/` |

---

## Ingestion Service

### `services/ingestion-service/`

Purpose: Owns document ingestion lifecycle from source registration through parsing, chunking, embedding, indexing, and audit events.

| Folder | Purpose |
|---|---|
| `domain/entities/` | `IngestionJob`, `KnowledgeSource`, `Document`, `DocumentChunk`. |
| `domain/value_objects/` | Source type, MIME type, checksum, chunk position, classification, ACL metadata. |
| `domain/services/` | Chunking rules, ingestion validation, duplicate detection. |
| `domain/events/` | `IngestionJobCreated`, `DocumentParsed`, `DocumentIndexed`, `IngestionFailed`. |
| `domain/policies/` | File size limits, source allowlists, tenant ingestion quotas. |
| `application/pipelines/` | End-to-end ingestion workflow orchestration. |
| `application/use_cases/` | Create job, cancel job, retry job, inspect status. |
| `ports/outbound/` | Object storage, parser, embedding provider, search index, metadata repository, event publisher. |
| `adapters/parsers/` | PDF, DOCX, Markdown, TXT parsing implementations. |
| `adapters/chunkers/` | Recursive, semantic, and code-aware chunking implementations. |
| `adapters/embeddings/` | Internal embedding REST API, OpenAI embeddings, local embeddings. |
| `adapters/search_index/` | Elasticsearch indexing adapter. |
| `infrastructure/workers/` | Background workers for long-running ingestion jobs. |

---

## Agent Service

### `services/agent-service/`

Purpose: Owns LangGraph workflows, agent state, checkpoints, tool orchestration, retries, and agent execution traces.

| Folder | Purpose |
|---|---|
| `domain/entities/` | `AgentRun`, `AgentStep`, `WorkflowCheckpoint`, `ToolCall`. |
| `domain/value_objects/` | Agent state ID, confidence score, checkpoint status, retry policy. |
| `domain/services/` | Agent policy decisions, confidence evaluation, tool selection rules. |
| `application/graphs/` | LangGraph graph definitions. |
| `application/nodes/` | Query understanding, retrieval planning, retrieval, code intelligence, summarization, response generation nodes. |
| `application/tools/` | Agent tools exposed to LangGraph nodes. |
| `application/checkpoints/` | Checkpoint serialization and resume logic. |
| `ports/outbound/` | LLM provider, retrieval client, code intelligence client, checkpoint store, audit publisher. |
| `adapters/langgraph/` | LangGraph runtime integration. |
| `adapters/llm/` | OpenAI-compatible, internal enterprise LLM, and mock LLM adapters. |
| `adapters/retrieval/` | Retrieval service client. |
| `adapters/code_intelligence/` | Code intelligence service client. |
| `infrastructure/workers/` | Async execution workers for agent runs. |

---

## Retrieval Service

### `services/retrieval-service/`

Purpose: Owns enterprise search, hybrid retrieval, semantic search, BM25, metadata filtering, reranking, compression, and citations.

| Folder | Purpose |
|---|---|
| `domain/entities/` | `SearchQuery`, `SearchResult`, `RetrievedChunk`, `Citation`. |
| `domain/value_objects/` | Score, rank, source filter, ACL filter, citation span. |
| `domain/ranking/` | Hybrid score fusion and ranking policies. |
| `domain/policies/` | Access filtering, result visibility, tenant isolation rules. |
| `application/use_cases/` | Search, build RAG context, rerank, compress context. |
| `ports/outbound/` | Search engine, metadata service, embedding provider, reranker, compressor. |
| `adapters/elasticsearch/` | Elasticsearch query builders, index client, mappings, and result mappers. |
| `adapters/rerankers/` | Local, external, or LLM-based reranking implementations. |
| `adapters/compressors/` | Context compression strategies. |
| `adapters/metadata/` | Metadata service client for document and ACL metadata. |
| `tests/evaluation/` | Golden-query retrieval evaluation and ranking regression tests. |

---

## Connectors

### `connectors/`

Purpose: Isolate external source integrations from core services so connectors can evolve independently and be tested against mocked third-party APIs.

| Folder | Purpose |
|---|---|
| `connector-sdk/` | Shared abstractions for connector auth, pagination, rate limiting, retries, errors, and sync cursors. |
| `gitlab/` | GitLab project, repository, branch, file tree, commit, and webhook integration. |
| `confluence/` | Confluence spaces, pages, attachments, labels, and permission extraction. |
| `local_repository/` | Local repository scanning, ignore rules, path filtering, and file metadata mapping. |
| `filesystem/` | Local file and folder ingestion support. |
| `sharepoint/` | Future SharePoint connector placeholder and design notes. |
| `jira/` | Future Jira connector placeholder and design notes. |

Connector rules:

- Connectors should not contain core business logic.
- Connectors should map external data into KnowledgeMesh source documents or repository models.
- Connector credentials should be referenced through secret IDs, not stored directly in connector state.
- Connector sync operations should be resumable and auditable.

---

## Observability

### `observability/`

Purpose: Centralize production telemetry configuration and operational conventions.

| Folder | Purpose |
|---|---|
| `opentelemetry/` | Collector configuration, sampling rules, exporters, and trace pipeline settings. |
| `prometheus/` | Prometheus scrape configuration, alert rules, and service discovery config. |
| `grafana/` | Dashboards and provisioning configuration. |
| `logging/` | Structured logging conventions and log collector configuration. |
| `tracing/` | Trace naming conventions, span attributes, and propagation rules. |
| `slo/` | Service-level objectives for APIs, ingestion, retrieval, and agent execution. |

Required telemetry dimensions:

- `tenant_id`
- `request_id`
- `correlation_id`
- `user_id`, where permitted
- `service_name`
- `operation_name`
- `agent_run_id`
- `ingestion_job_id`
- `repository_id`

---

## Tests

### `tests/`

Purpose: Cross-cutting test suites that validate the platform as an integrated system.

| Folder | Purpose |
|---|---|
| `contract/` | OpenAPI and AsyncAPI compatibility tests between services and clients. |
| `integration/` | Multi-service tests using PostgreSQL, Elasticsearch, object storage, and mocked external providers. |
| `e2e/` | End-to-end browser and API workflows such as login, ingest, search, chat, and cite. |
| `security/` | RBAC, tenant isolation, ACL filtering, JWT validation, and prompt-injection scenarios. |
| `performance/` | Load, latency, throughput, and indexing performance tests. |
| `retrieval-evaluation/` | Golden-query evaluation, citation correctness, recall, precision, and groundedness checks. |
| `fixtures/` | Test documents, repositories, tenants, users, roles, and expected outputs. |

Service-level tests remain inside each service. Cross-service tests live here.

---

## Infrastructure

### `infra/`

Purpose: Runtime packaging, deployment, environment provisioning, and search/database setup.

| Folder | Purpose |
|---|---|
| `docker/` | Dockerfiles and image-specific build assets. |
| `compose/` | Docker Compose files for local development, tests, and observability. |
| `kubernetes/` | Raw Kubernetes manifests and environment overlays. |
| `helm/` | Helm chart for Kubernetes deployments. |
| `terraform/` | Cloud or on-prem infrastructure provisioning modules and environments. |
| `elasticsearch/` | Index templates, ingest pipelines, aliases, and search setup scripts. |
| `postgres/` | Database migration support and seed data. |

---

## Shared Packages

### `packages/`

Purpose: Shared assets with stable ownership and versioned internal APIs.

| Folder | Purpose |
|---|---|
| `contracts/` | OpenAPI, AsyncAPI, JSON Schema, generated Python models, and generated TypeScript types. |
| `python-common/` | Shared Python utilities for config, telemetry, security, database sessions, errors, events, and tests. |
| `ui/` | Shared frontend UI components, tokens, hooks, and helpers. |
| `typescript-client/` | Generated or hand-maintained TypeScript clients for backend APIs. |
| `security/` | Shared RBAC policies, JWT validation helpers, audit conventions, and policy definitions. |
| `telemetry/` | Shared Python and TypeScript telemetry helpers. |

Rule: shared packages must not become dumping grounds. Promote code here only after two or more services need the same stable behavior.

---

## Clean Architecture Dependency Rule

Dependencies must point inward:

```text
infrastructure -> adapters -> application -> domain
```

Allowed:

- `application` depends on `domain`.
- `adapters` depend on `application` ports.
- `infrastructure` wires concrete adapters.
- `domain` depends on no framework.

Not allowed:

- Domain importing FastAPI, SQLAlchemy, Elasticsearch, LangGraph, or HTTP clients.
- Application use cases constructing infrastructure clients directly.
- API controllers containing business rules.
- Connectors bypassing ingestion or metadata use cases.

---

## MVP Repository Subset

For the first 6-8 weeks, build this subset first:

```text
apps/web/
services/metadata-service/
services/ingestion-service/
services/retrieval-service/
services/agent-service/
services/chat-service/
services/code-intelligence-service/
connectors/gitlab/
connectors/local_repository/
packages/contracts/
packages/python-common/
infra/compose/
infra/elasticsearch/
observability/opentelemetry/
observability/prometheus/
observability/grafana/
tests/integration/
tests/e2e/
tests/security/
```

Deferred until after MVP:

- `sharepoint/`
- `jira/`
- full Terraform production environments
- advanced policy engine package
- deep performance test suite
- workflow marketplace structure

---

## Recommended Ownership Boundaries

| Area | Owner Profile |
|---|---|
| `apps/web/` | Staff Frontend Engineer |
| `services/*` | Staff Software Engineer |
| `services/agent-service/` | Principal AI Architect |
| `services/retrieval-service/` | Search and Retrieval Expert |
| `connectors/*` | Platform Engineer |
| `infra/*` | DevOps Architect |
| `observability/*` | Platform Engineer / DevOps Architect |
| `packages/security/` | Security Architect |
| `docs/architecture/` | Enterprise Architect |


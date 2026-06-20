# KnowledgeMesh Implementation Plan

**Document purpose:** MVP delivery plan based on the approved KnowledgeMesh enterprise architecture.

**MVP target:** 6-8 weeks

**Primary delivery goal:** A production-shaped MVP with authenticated chat, document and GitLab ingestion, hybrid retrieval, LangGraph orchestration, citations, audit logging, observability, Docker local runtime, and Kubernetes-ready packaging.

---

## 1. Sprint-Wise Roadmap

Assumption: one sprint equals one week. For a 6-8 week MVP, the critical path is platform foundation, ingestion, retrieval, chat, LangGraph workflow, GitLab source-code intelligence, and operational hardening.

### Sprint 0: Project Foundation

Duration: 2-3 days, or folded into Sprint 1.

Deliverables:

- Monorepo structure
- Backend service template
- Frontend app template
- Docker Compose baseline
- Shared configuration conventions
- OpenAPI contract location
- CI skeleton
- Architecture decision records folder

Exit criteria:

- Developers can run a minimal local stack.
- API health endpoint works.
- Frontend shell can call backend health endpoint.

### Sprint 1: Platform Skeleton And Auth Foundation

Deliverables:

- FastAPI backend skeleton
- Next.js frontend shell
- PostgreSQL metadata database
- SQLAlchemy 2.x setup
- Alembic migrations
- JWT validation middleware
- Tenant context middleware
- User, tenant, role, permission tables
- Basic audit event model
- OpenTelemetry instrumentation baseline

Exit criteria:

- Authenticated API requests carry user and tenant context.
- Health, readiness, and metrics endpoints exist.
- Basic admin seed data can be created.

### Sprint 2: Document Ingestion And Metadata

Deliverables:

- Ingestion job API
- Local file ingestion
- Markdown parser
- TXT parser
- PDF parser baseline
- Chunking strategy
- Metadata extraction
- Raw file storage adapter
- Embedding provider abstraction
- Internal mock embedding adapter for local development
- Ingestion job status UI

Exit criteria:

- User can ingest Markdown, TXT, and PDF files locally.
- Chunks and metadata are persisted.
- Ingestion status is visible in UI.

### Sprint 3: Elasticsearch Hybrid Retrieval

Deliverables:

- Elasticsearch 9.x local container setup
- Index templates and mappings
- Chunk index writer
- BM25 search
- Vector search
- Metadata filtering
- Tenant and ACL filtering
- Hybrid score fusion
- Retrieval API
- Search UI

Exit criteria:

- User can search ingested content.
- Search results respect tenant and ACL filters.
- Results include document, chunk, score, and source metadata.

### Sprint 4: Chat And RAG Context Generation

Deliverables:

- Chat session API
- Message persistence
- RAG context builder
- Citation generation
- Context compression baseline
- Provider-agnostic LLM adapter
- OpenAI-compatible API adapter
- Chat UI
- Streaming response path if provider supports it

Exit criteria:

- User can ask questions against ingested knowledge.
- Answers include citations.
- Chat sessions are persisted.

### Sprint 5: LangGraph Agent Workflow

Deliverables:

- Agent state model
- Query Understanding Agent
- Retrieval Planning Agent
- Knowledge Retrieval Agent
- Summarization Agent
- Response Generation Agent
- Checkpoint persistence
- Retry policies
- Agent execution trace model
- Agent run inspection API

Exit criteria:

- Chat requests can execute through LangGraph.
- Agent steps and checkpoints are persisted.
- Failed transient steps retry with bounded policy.

### Sprint 6: GitLab Connector And Code Intelligence MVP

Deliverables:

- GitLab repository registration
- GitLab token secret handling
- Repository sync worker
- Branch and file metadata extraction
- Tree-sitter parsing baseline
- Symbol extraction for priority languages
- Code chunking
- Code index mappings
- Code search API
- Code-aware retrieval path

Exit criteria:

- User can register a GitLab repository.
- Repository files and symbols are indexed.
- Chat can retrieve code context with citations to files.

### Sprint 7: Production Hardening

Deliverables:

- RBAC enforcement pass
- Audit logging coverage pass
- Structured logging
- Prometheus metrics
- Grafana starter dashboards
- Docker image builds
- Helm chart baseline
- CI security scanning
- Contract tests
- Integration tests
- Load and smoke test scripts

Exit criteria:

- MVP can run locally with Docker Compose.
- MVP can be deployed to Kubernetes with Helm.
- CI verifies lint, unit tests, security scans, image build, and integration smoke tests.

### Sprint 8: Stabilization And Demo Readiness

Optional but recommended for enterprise rollout.

Deliverables:

- Bug fixing
- UX polish
- Operational runbook
- Admin setup guide
- Evaluation dataset
- Retrieval quality checks
- Backup and restore validation
- Release notes

Exit criteria:

- Release candidate is stable.
- Known limitations are documented.
- MVP is suitable for stakeholder review.

---

## 2. Repository Structure

Recommended monorepo:

```text
knowledgemesh/
  apps/
    web/
      app/
      components/
      features/
      lib/
      public/
      tests/
    api-gateway/
      src/
      tests/
  services/
    auth-service/
      src/
      tests/
    chat-service/
      src/
      tests/
    retrieval-service/
      src/
      tests/
    ingestion-service/
      src/
      tests/
    agent-orchestration-service/
      src/
      tests/
    code-intelligence-service/
      src/
      tests/
    metadata-service/
      src/
      tests/
    administration-service/
      src/
      tests/
  packages/
    contracts/
      openapi/
      schemas/
    python-common/
      knowledgemesh_common/
    ui/
    telemetry/
    security/
  infra/
    docker/
      compose.yaml
      compose.observability.yaml
    helm/
      knowledgemesh/
    kubernetes/
    terraform/
    elasticsearch/
      index-templates/
      ingest-pipelines/
    observability/
      prometheus/
      grafana/
      otel/
  docs/
    architecture/
    adr/
    runbooks/
  scripts/
    dev/
    ci/
    migrations/
```

Service internal structure:

```text
src/
  domain/
  application/
  ports/
    inbound/
    outbound/
  adapters/
    api/
    persistence/
    search/
    events/
    llm/
    connectors/
  infrastructure/
    config/
    telemetry/
    security/
  main.py
```

MVP simplification:

- Start with deployable service boundaries in code.
- During early MVP, some services may share one FastAPI process behind clear module boundaries.
- Preserve API, domain, and adapter boundaries so services can split later without redesign.

---

## 3. Backend Implementation Sequence

### Phase 1: Shared Backend Foundation

1. Create `python-common` package.
2. Add configuration loader using Pydantic settings.
3. Add structured logging helper.
4. Add OpenTelemetry helper.
5. Add database session management.
6. Add standard API error model.
7. Add request ID and correlation ID middleware.
8. Add tenant context middleware.
9. Add JWT validation abstraction.

### Phase 2: Metadata And Auth

1. Define SQLAlchemy models for tenant, user, role, permission, audit event.
2. Add Alembic setup.
3. Implement current-user endpoint.
4. Implement RBAC dependency.
5. Implement audit event writer.
6. Add admin seed script for local development.

### Phase 3: Ingestion

1. Implement ingestion job aggregate.
2. Add ingestion job API.
3. Implement raw file storage adapter.
4. Implement Markdown parser.
5. Implement TXT parser.
6. Implement PDF parser.
7. Implement chunking service.
8. Implement metadata extraction.
9. Implement embedding provider port.
10. Implement local/mock embedding adapter.
11. Persist chunks and metadata.

### Phase 4: Retrieval

1. Add Elasticsearch client adapter.
2. Create index templates.
3. Implement chunk index writer.
4. Implement BM25 query builder.
5. Implement vector query builder.
6. Implement metadata and ACL filters.
7. Implement hybrid score fusion.
8. Implement reranker interface with simple MVP fallback.
9. Implement context compression.
10. Implement citation builder.

### Phase 5: Chat

1. Implement conversation and message models.
2. Implement session API.
3. Implement message API.
4. Implement LLM provider port.
5. Implement OpenAI-compatible adapter.
6. Implement RAG answer generation.
7. Persist answer, citations, and token metadata.

### Phase 6: Agent Orchestration

1. Implement LangGraph state model.
2. Implement graph nodes.
3. Add checkpoint persistence.
4. Add retry policies.
5. Add agent run and step models.
6. Add agent run inspection API.
7. Wire chat flow to agent orchestration.

### Phase 7: Code Intelligence

1. Implement repository aggregate.
2. Add repository registration API.
3. Add GitLab connector adapter.
4. Add repository sync worker.
5. Add Tree-sitter parsing adapter.
6. Add symbol extraction.
7. Add code chunking.
8. Add code indexing.
9. Add code retrieval path.

---

## 4. Frontend Implementation Sequence

### Phase 1: App Foundation

1. Create Next.js app with TypeScript.
2. Configure Tailwind CSS and shadcn/ui.
3. Add layout shell with navigation.
4. Add API client wrapper.
5. Add auth session handling.
6. Add error boundary and loading states.

### Phase 2: Admin And Source Management

1. Add source list page.
2. Add source registration form.
3. Add local document upload flow.
4. Add ingestion job status view.
5. Add repository registration page.
6. Add GitLab connection form.

### Phase 3: Search Experience

1. Add enterprise search page.
2. Add query input.
3. Add filters for source type, date, tags, and classification.
4. Add search result list.
5. Add citation/source preview panel.
6. Add empty, loading, and error states.

### Phase 4: Chat Experience

1. Add chat session list.
2. Add chat conversation view.
3. Add message composer.
4. Add streaming response display if available.
5. Add citations panel.
6. Add agent trace drawer.

### Phase 5: Observability And Admin MVP

1. Add ingestion job dashboard.
2. Add agent run dashboard.
3. Add audit event viewer.
4. Add basic tenant/user admin views.
5. Add health status page.

Frontend design constraints:

- Operational, dense, enterprise UI.
- Avoid marketing landing pages.
- Prioritize search, chat, ingestion, and admin workflows.
- Keep source metadata and citations visible.
- Make agent execution inspectable without overwhelming normal users.

---

## 5. LangGraph Implementation Sequence

### Step 1: State And Persistence

Define `KnowledgeMeshAgentState`:

```text
request_id
tenant_id
user_id
query
normalized_query
intent
retrieval_plan
selected_sources
retrieved_chunks
code_context
compressed_context
citations
draft_answer
final_answer
confidence_score
policy_decisions
errors
checkpoints
```

Persist:

- Agent run
- Agent step
- State checkpoint
- Tool call metadata
- Error and retry history

### Step 2: Graph Nodes

Implement nodes in this order:

1. Query Understanding Agent
2. Retrieval Planning Agent
3. Knowledge Retrieval Agent
4. Summarization Agent
5. Response Generation Agent
6. Code Intelligence Agent

### Step 3: Tools

Initial tools:

- `hybrid_search`
- `get_document_metadata`
- `get_code_context`
- `compress_context`
- `generate_citations`
- `policy_check`

### Step 4: Control Flow

Add conditional edges:

- Knowledge-only query
- Code-aware query
- Mixed architecture query
- Low-confidence retrieval
- Restricted-data review
- Recoverable failure

### Step 5: Reliability

Add:

- Per-node timeout
- Bounded retries
- Fallback LLM provider
- Partial answer behavior
- Human review checkpoint
- Agent trace API

---

## 6. Elasticsearch Setup

### Local Development

Use Docker Compose service:

```text
elasticsearch
  version: 9.x
  single-node mode for local development
  security enabled where practical
  persistent volume
```

### MVP Indices

```text
km-document-chunks-v1
km-code-files-v1
km-code-symbols-v1
km-audit-events-v1
```

### Index Setup Sequence

1. Create index templates.
2. Add analyzers for text fields.
3. Add dense vector mapping for embeddings.
4. Add keyword fields for tenant, source, ACL, and classification.
5. Add aliases:
   - `km-document-chunks`
   - `km-code-files`
   - `km-code-symbols`
6. Add reindex script.
7. Add index health check.

### Search Implementation Order

1. BM25 only.
2. Vector search only.
3. Hybrid search.
4. Metadata filters.
5. ACL filters.
6. Score fusion.
7. Reranking.
8. Context compression.
9. Citation generation.

---

## 7. GitLab Connector Implementation

### Capabilities

- Register GitLab instance URL.
- Store access token securely.
- List accessible projects.
- Register project for indexing.
- Sync default branch.
- Sync selected branches.
- Pull file tree.
- Pull file contents.
- Pull commit metadata.
- Extract file metadata.
- Index source code chunks and symbols.

### Implementation Sequence

1. Define GitLab connector port.
2. Implement GitLab REST adapter.
3. Add secret reference model for tokens.
4. Add repository registration API.
5. Add sync job model.
6. Add project metadata fetch.
7. Add branch metadata fetch.
8. Add file tree fetch.
9. Add file content fetch with size limits.
10. Add ignore rules for binaries, generated files, lock files, and large files.
11. Add Tree-sitter parser integration.
12. Add symbol extraction.
13. Add code chunking.
14. Add Elasticsearch indexing.
15. Add incremental sync based on commit SHA.

### MVP Language Priority

1. Python
2. TypeScript
3. JavaScript
4. Java

### Safety Controls

- Per-repository ACLs
- Tenant isolation
- Token encryption or Vault-backed reference
- Rate limit handling
- File size limits
- Repository allowlist
- Audit events for repository sync and search

---

## 8. CI/CD Setup

### Pull Request Pipeline

```text
install dependencies
lint
format check
type check
unit tests
OpenAPI validation
security scan
dependency scan
Docker build
```

### Main Branch Pipeline

```text
PR pipeline
integration tests
container image publish
SBOM generation
image signing
Helm chart package
deploy to dev
smoke tests
```

### Release Pipeline

```text
version tag
database migration validation
deploy to staging
staging smoke tests
manual approval
deploy to production
post-deploy health checks
rollback on failure
```

### Recommended Tools

- GitHub Actions or GitLab CI
- Ruff for Python linting
- Pyright or mypy for Python typing
- Pytest for backend tests
- ESLint for frontend linting
- TypeScript compiler for frontend type checks
- Playwright for frontend integration tests
- Trivy or Grype for image scans
- Semgrep and Bandit for static security checks
- Helm lint for chart validation

---

## 9. Docker Setup

### Local Docker Compose Services

```text
web
api
worker
postgres
elasticsearch
object-storage
otel-collector
prometheus
grafana
```

### Docker Image Strategy

- Separate images for frontend, API, and workers.
- Multi-stage builds.
- Non-root runtime users.
- Health checks.
- Minimal runtime images.
- Environment-driven configuration.
- No secrets baked into images.

### Compose Profiles

```text
default: web, api, worker, postgres, elasticsearch
observability: otel-collector, prometheus, grafana
full: all services
```

### MVP Runtime Commands

```text
docker compose up web api worker postgres elasticsearch
docker compose --profile observability up
```

---

## 10. Testing Strategy

### Backend Tests

- Domain unit tests
- Use-case tests
- Adapter integration tests
- Database migration tests
- API contract tests
- Authorization tests
- Retrieval quality tests
- LangGraph node tests
- Agent workflow tests
- Connector tests with mocked GitLab API

### Frontend Tests

- Component tests
- API client tests
- Form validation tests
- Chat interaction tests
- Search page tests
- Ingestion workflow tests
- Playwright smoke tests

### Search And RAG Evaluation

- Golden query set
- Expected source recall
- Citation correctness checks
- Answer groundedness checks
- Retrieval latency checks
- Reranking regression checks

### Security Tests

- JWT validation tests
- RBAC tests
- Tenant isolation tests
- ACL filtering tests
- Secret handling checks
- Prompt injection scenario tests
- Audit logging coverage checks

### Operational Tests

- Health check tests
- Metrics endpoint tests
- Trace propagation tests
- Docker Compose smoke tests
- Helm template tests
- Kubernetes readiness probe tests

---

## Effort Estimate

### Estimate Summary

| Team Size | MVP Duration | Delivery Confidence | Notes |
|---|---:|---|---|
| 1 engineer | 10-14 weeks | Medium-low for 6-8 weeks | Can build a narrow vertical slice, but production hardening and GitLab code intelligence will likely slip |
| 2 engineers | 7-9 weeks | Medium | Feasible if scope is disciplined and one engineer owns frontend plus platform while one owns backend plus retrieval |
| 4 engineers | 6-8 weeks | High | Best fit for target timeline with parallel backend, frontend, AI/retrieval, and DevOps workstreams |

### 1 Engineer Plan

Realistic MVP in 6-8 weeks:

- Single FastAPI backend process with modular boundaries
- Minimal Next.js UI
- Local document ingestion
- Basic Elasticsearch hybrid search
- Basic chat with citations
- Simple LangGraph workflow
- GitLab connector limited to one project and default branch
- Docker Compose only

Likely deferred:

- Helm
- Full RBAC admin UI
- Rich agent trace UI
- Advanced code symbol graph
- Production-grade CI/CD
- Deep observability

Recommended timeline: 10-14 weeks for the full MVP described in this plan.

### 2 Engineer Plan

Recommended split:

- Engineer 1: backend foundation, ingestion, retrieval, LangGraph, GitLab connector
- Engineer 2: frontend, auth UX, admin workflows, CI/CD, Docker, tests

Realistic delivery:

- 7-9 weeks for full MVP
- 6-8 weeks if GitLab code intelligence is kept intentionally narrow

Risks:

- Context switching between DevOps and frontend
- Retrieval quality tuning may compete with feature completion
- LangGraph reliability may need extra stabilization

### 4 Engineer Plan

Recommended split:

- Engineer 1: backend platform, auth, metadata, audit
- Engineer 2: ingestion, Elasticsearch, retrieval, RAG
- Engineer 3: LangGraph, LLM adapters, GitLab connector, code intelligence
- Engineer 4: frontend, CI/CD, Docker, Helm, observability

Realistic delivery:

- 6-8 weeks for production-shaped MVP
- Better test coverage and operational readiness
- Cleaner service boundaries
- More reliable stakeholder demo

---

## MVP Priority Stack

Highest priority:

1. Authenticated tenant-aware platform shell
2. Document ingestion
3. Elasticsearch hybrid retrieval
4. Chat with citations
5. LangGraph orchestration
6. GitLab repository ingestion
7. Audit logging
8. Docker Compose runtime
9. CI quality gates
10. Observability baseline

Explicit MVP non-goals:

- SharePoint connector
- Jira connector
- Multi-region disaster recovery
- Full policy engine
- Advanced workflow marketplace
- Custom fine-tuned models
- Enterprise billing or chargeback

---

## Recommended Delivery Approach

For a 6-8 week MVP, use the 4-engineer plan if possible. With 2 engineers, reduce GitLab scope to default-branch ingestion and basic file-level code retrieval. With 1 engineer, deliver a credible vertical slice first and avoid pretending the result is production complete.

The MVP should optimize for a working end-to-end flow:

```text
Login
  -> ingest enterprise documents
  -> ingest GitLab repository
  -> search knowledge
  -> ask question
  -> retrieve cited context
  -> execute LangGraph workflow
  -> generate cited answer
  -> inspect audit and agent trace
```

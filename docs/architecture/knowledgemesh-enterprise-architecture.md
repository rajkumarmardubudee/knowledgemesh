# KnowledgeMesh Enterprise Architecture

**Document purpose:** CIO-review architecture blueprint for an enterprise-grade AI platform.

**Platform name:** KnowledgeMesh

**Positioning:** Enterprise Knowledge Operating System for enterprise search, source-code intelligence, agentic AI workflows, enterprise RAG, developer onboarding, knowledge retention, incident knowledge discovery, and architecture knowledge discovery.

**Date:** June 18, 2026

---

## 1. High-Level Architecture

KnowledgeMesh is a modular, service-oriented platform built using hexagonal architecture, domain-driven design, clean architecture, SOLID principles, event-driven integration where appropriate, and Twelve-Factor App practices.

```text
Users / Developers / Architects / SREs
        |
        v
Next.js Web App
        |
API Gateway / BFF
        |
 -------------------------------------------------------------
 | Auth | Chat | Retrieval | Agents | Ingestion | Code Intel |
 -------------------------------------------------------------
        |
 -------------------------------------------------------------
 | Metadata DB | Elasticsearch | Object Store | Event Bus     |
 | PostgreSQL  | Hybrid Search | Raw Files    | Kafka/NATS    |
 -------------------------------------------------------------
        |
 -------------------------------------------------------------
 | LLM Providers | Embedding Providers | GitLab | Confluence |
 -------------------------------------------------------------
        |
Observability: OpenTelemetry, Prometheus, Grafana, Logs, Traces
```

Core architectural principles:

- Keep UI, APIs, domain logic, infrastructure adapters, AI providers, and search backends independently replaceable.
- Model each core service with inbound ports, outbound ports, adapters, and isolated domain logic.
- Use event-driven workflows for ingestion, indexing, code intelligence, and long-running agent execution.
- Enforce tenant, user, group, and document-level access before retrieval and before generation.
- Treat observability, auditability, and security as platform capabilities, not optional add-ons.

Core services:

1. Knowledge Ingestion Service
2. Source Code Intelligence Service
3. Retrieval Service
4. Agent Orchestration Service
5. Chat Service
6. Authentication Service
7. Metadata Service
8. Administration Service
9. Observability Service

---

## 2. C4 Diagrams

### C4 Context

```mermaid
flowchart LR
    User[Enterprise User]
    Dev[Developer]
    Admin[Platform Admin]
    KM[KnowledgeMesh Platform]

    GitLab[GitLab]
    Conf[Confluence]
    Files[Enterprise Files]
    LLM[LLM Providers]
    Emb[Embedding Providers]
    SSO[Enterprise SSO / OIDC]
    Obs[Observability Stack]

    User --> KM
    Dev --> KM
    Admin --> KM

    KM --> GitLab
    KM --> Conf
    KM --> Files
    KM --> LLM
    KM --> Emb
    KM --> SSO
    KM --> Obs
```

### C4 Container

```mermaid
flowchart TB
    Web[Next.js Web App]
    Gateway[API Gateway / BFF]

    Auth[Auth Service]
    Chat[Chat Service]
    Agent[Agent Orchestration Service]
    Retrieval[Retrieval Service]
    Ingestion[Knowledge Ingestion Service]
    Code[Source Code Intelligence Service]
    Metadata[Metadata Service]
    Admin[Administration Service]

    ES[(Elasticsearch 9.x)]
    PG[(PostgreSQL)]
    Obj[(Object Storage)]
    Bus[(Event Bus)]
    OTel[OpenTelemetry Collector]

    Web --> Gateway
    Gateway --> Auth
    Gateway --> Chat
    Gateway --> Retrieval
    Gateway --> Agent
    Gateway --> Admin

    Chat --> Agent
    Agent --> Retrieval
    Retrieval --> ES
    Retrieval --> Metadata
    Ingestion --> Bus
    Code --> Bus
    Bus --> Retrieval
    Ingestion --> Obj
    Ingestion --> PG
    Code --> PG
    Metadata --> PG

    Auth --> PG
    Gateway --> OTel
    Agent --> OTel
    Retrieval --> OTel
```

---

## 3. Component Diagrams

### Retrieval Service

```mermaid
flowchart LR
    API[Retrieval API]
    Planner[Query Planner]
    Hybrid[Hybrid Search Engine]
    Filter[Metadata Filter Engine]
    Rerank[Reranker]
    Compress[Context Compressor]
    Cite[Citation Builder]

    ES[(Elasticsearch)]
    Meta[(Metadata DB)]

    API --> Planner
    Planner --> Hybrid
    Hybrid --> ES
    Hybrid --> Filter
    Filter --> Meta
    Filter --> Rerank
    Rerank --> Compress
    Compress --> Cite
```

### Agent Orchestration Service

```mermaid
flowchart TB
    Q[Query Understanding Agent]
    P[Retrieval Planning Agent]
    R[Knowledge Retrieval Agent]
    C[Code Intelligence Agent]
    S[Summarization Agent]
    G[Response Generation Agent]
    H[Human Review Checkpoint]

    Q --> P
    P --> R
    P --> C
    R --> S
    C --> S
    S --> H
    H --> G
```

### Knowledge Ingestion Service

```mermaid
flowchart LR
    Source[Knowledge Source]
    Connector[Connector Adapter]
    Raw[Raw Object Storage]
    Parser[Parser]
    Normalize[Normalizer]
    Chunk[Chunker]
    Meta[Metadata Extractor]
    ACL[ACL Extractor]
    Embed[Embedding Adapter]
    Index[Index Writer]

    Source --> Connector
    Connector --> Raw
    Raw --> Parser
    Parser --> Normalize
    Normalize --> Chunk
    Chunk --> Meta
    Chunk --> ACL
    Chunk --> Embed
    Embed --> Index
```

---

## 4. Folder Structure

```text
knowledgemesh/
  apps/
    web/                         # Next.js, React, TypeScript, Tailwind, shadcn/ui
    api-gateway/                 # BFF / edge API
  services/
    auth-service/
    chat-service/
    agent-orchestration-service/
    retrieval-service/
    ingestion-service/
    code-intelligence-service/
    metadata-service/
    administration-service/
  packages/
    contracts/                   # OpenAPI, shared schemas
    ui/                          # shared UI components
    telemetry/                   # tracing/logging helpers
    security/                    # authz policies, JWT validation
  infra/
    docker/
    helm/
    kubernetes/
    terraform/
    observability/
  docs/
    architecture/
    adr/
    runbooks/
```

Recommended backend service structure:

```text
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
  ports/
    inbound/
    outbound/
  adapters/
    api/
    persistence/
    search/
    llm/
    events/
    connectors/
  infrastructure/
    config/
    telemetry/
    security/
  tests/
    unit/
    integration/
    contract/
```

---

## 5. Domain Model

Core aggregates:

```text
Tenant
User
Role
Permission
KnowledgeSource
Document
DocumentChunk
Embedding
SearchIndex
Citation
Conversation
Message
AgentRun
AgentStep
WorkflowCheckpoint
Repository
CodeFile
CodeSymbol
CodeReference
IngestionJob
AuditEvent
AccessPolicy
```

Key relationships:

```text
Tenant 1-* User
Tenant 1-* KnowledgeSource
KnowledgeSource 1-* Document
Document 1-* DocumentChunk
DocumentChunk 1-* Embedding
Conversation 1-* Message
Conversation 1-* AgentRun
AgentRun 1-* AgentStep
Repository 1-* CodeFile
CodeFile 1-* CodeSymbol
User 1-* AuditEvent
Tenant 1-* AccessPolicy
```

Primary bounded contexts:

- Identity and Access
- Knowledge Ingestion
- Retrieval
- Agent Orchestration
- Conversation
- Code Intelligence
- Metadata
- Administration
- Observability and Audit

---

## 6. API Contracts

Representative API surface:

| Area | Endpoint | Purpose |
|---|---|---|
| Auth | `POST /auth/token` | Exchange OIDC/JWT |
| Auth | `GET /auth/me` | Current user context |
| Chat | `POST /chat/sessions` | Start conversation |
| Chat | `POST /chat/sessions/{id}/messages` | Ask question |
| Retrieval | `POST /retrieval/search` | Hybrid search |
| Retrieval | `POST /retrieval/rag-context` | Build cited context |
| Agents | `POST /agents/runs` | Start LangGraph workflow |
| Agents | `GET /agents/runs/{id}` | Inspect execution |
| Ingestion | `POST /ingestion/jobs` | Create ingestion job |
| Ingestion | `GET /ingestion/jobs/{id}` | Job status |
| Code Intel | `POST /code/repositories` | Register repository |
| Code Intel | `GET /code/symbols/search` | Search code symbols |
| Metadata | `GET /metadata/documents/{id}` | Document metadata |
| Admin | `POST /admin/policies` | Manage access policy |
| Audit | `GET /audit/events` | Audit search |

API standards:

- OpenAPI 3.1
- Pydantic v2 request and response schemas
- Correlation IDs and request IDs
- Tenant context on every protected request
- Structured errors with stable error codes
- Pagination for list APIs
- Idempotency keys for job creation
- Contract tests between frontend, gateway, and services

---

## 7. LangGraph Design

### Agents

1. Query Understanding Agent
2. Retrieval Planning Agent
3. Knowledge Retrieval Agent
4. Code Intelligence Agent
5. Summarization Agent
6. Response Generation Agent

### State Model

```text
KnowledgeMeshAgentState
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

### Workflow

```mermaid
flowchart LR
    Start --> Understand
    Understand --> Plan
    Plan --> RetrieveKnowledge
    Plan --> RetrieveCode
    RetrieveKnowledge --> Summarize
    RetrieveCode --> Summarize
    Summarize --> PolicyCheck
    PolicyCheck -->|approved| Generate
    PolicyCheck -->|needs review| HumanReview
    HumanReview --> Generate
    Generate --> End
```

### Checkpoints

Persist checkpoints after:

- `query_understood`
- `retrieval_plan_created`
- `knowledge_retrieved`
- `code_context_retrieved`
- `summary_created`
- `policy_checked`
- `human_review_completed`
- `answer_generated`

### Retries

Use bounded retries for:

- LLM timeout
- Embedding provider timeout
- Elasticsearch transient failure
- GitLab API rate limit
- Confluence connector failure
- Reranker failure

### Human-in-the-loop Extension Points

- Low confidence answer
- Restricted source requested
- Privileged codebase queried
- Incident or postmortem answer
- Architecture decision recommendation
- External connector access failure

---

## 8. Elasticsearch Design

Logical indices:

```text
km-documents-v1
km-document-chunks-v1
km-code-files-v1
km-code-symbols-v1
km-agent-runs-v1
km-audit-events-v1
```

Document chunk index fields:

```text
tenant_id: keyword
source_id: keyword
document_id: keyword
chunk_id: keyword
content: text
content_vector: dense_vector
title: text
source_type: keyword
acl_subjects: keyword
tags: keyword
created_at: date
updated_at: date
classification: keyword
citation_url: keyword
```

Search strategy:

1. Validate tenant and user access.
2. Apply metadata and ACL filters.
3. Run BM25 query.
4. Run vector kNN query.
5. Fuse results using reciprocal rank fusion or weighted score fusion.
6. Rerank top N.
7. Compress context.
8. Generate citations from stable document and chunk IDs.

Retrieval capabilities:

- Hybrid search
- Semantic search
- BM25
- Metadata filtering
- Reranking
- Context compression
- Citation generation

---

## 9. Ingestion Architecture

Pipeline:

```text
Connector
  -> Raw Object Storage
  -> Parser
  -> Normalizer
  -> Chunker
  -> Metadata Extractor
  -> ACL Extractor
  -> Embedding Generator
  -> Index Writer
  -> Audit Event
```

Supported sources:

- PDF
- DOCX
- Markdown
- TXT
- Confluence
- GitLab
- Local repositories
- SharePoint, future
- Jira, future

Event-driven ingestion events:

```text
ingestion.job.created
document.raw.stored
document.parsed
document.chunked
document.embedded
document.indexed
ingestion.job.failed
```

Operational requirements:

- Resumable ingestion jobs
- Dead-letter queues
- Source-specific rate limiting
- Checksum-based duplicate detection
- Index versioning
- Reindex workflows
- Per-tenant quota controls

---

## 10. Source Code Intelligence Architecture

Core capabilities:

- Repository registration
- GitLab sync
- Local repository ingestion
- Branch-aware indexing
- Tree-sitter parsing
- Symbol extraction
- Dependency graph extraction
- Code ownership metadata
- README and ADR linking
- Commit metadata enrichment
- Semantic code search
- Architecture discovery
- Developer onboarding query support

Pipeline:

```text
Repo Clone/Sync
  -> File Classifier
  -> Tree-sitter Parser
  -> Symbol Extractor
  -> Dependency Analyzer
  -> Chunker
  -> Embedding Generator
  -> Code Index Writer
  -> Metadata Linker
```

Code entities:

```text
Repository
Branch
Commit
File
Symbol
Function
Class
Interface
Import
Dependency
Owner
ArchitectureDecision
```

---

## 11. Security Architecture

Required controls:

- OIDC enterprise SSO
- OAuth2 authorization flows
- JWT access tokens
- Refresh token rotation
- RBAC
- Tenant isolation
- Document-level ACLs
- Code repository ACLs
- Audit logging
- Secrets via Kubernetes Secrets or Vault
- Encryption in transit
- Encryption at rest
- PII and classified-data tagging
- Prompt injection filtering
- Output policy checks
- Admin action approvals

Authorization model:

```text
Subject: user, group, service account
Resource: document, chunk, repository, agent workflow, admin function
Action: read, search, ingest, administer, approve
Condition: tenant, classification, source ACL, time, environment
```

Security enforcement points:

- API gateway authentication
- Service-to-service authorization
- Retrieval-time ACL filtering
- Agent tool authorization
- LLM prompt and response policy checks
- Admin action audit logging
- Secret access audit logging

---

## 12. Deployment Architecture

Production deployment model:

```text
Kubernetes namespace per environment
Helm chart per service
Horizontal Pod Autoscaling
Separate worker deployments for ingestion and agents
Elasticsearch managed or dedicated cluster
PostgreSQL managed HA
Object storage S3-compatible
OpenTelemetry Collector as DaemonSet/Deployment
Prometheus and Grafana
Ingress with TLS
NetworkPolicies
PodDisruptionBudgets
```

Environments:

```text
dev
test
staging
prod
prod-dr
```

Runtime configuration:

- Environment variables for deploy-time configuration
- No hardcoded provider keys or endpoints
- Externalized secrets
- Readiness, liveness, and startup probes
- Graceful shutdown for workers
- Separate scaling policies for APIs and background jobs

---

## 13. CI/CD Architecture

Pipeline stages:

```text
lint
type check
unit tests
contract tests
security scan
dependency scan
container build
SBOM generation
image signing
integration tests
Helm validation
deploy to dev
approval gate
deploy to staging
smoke tests
approval gate
deploy to production
post-deploy verification
```

Recommended controls:

- GitOps with Argo CD or Flux
- OIDC-based CI credentials
- SLSA-aligned provenance
- Trivy or Grype image scanning
- Semgrep and Bandit for code scanning
- Alembic migration checks
- OpenAPI breaking-change checks
- Automated rollback on failed production smoke tests

---

## 14. Technology Decisions With Justification

| Area | Decision | Justification |
|---|---|---|
| Frontend | Next.js 15+, React 19+, TypeScript, Tailwind CSS, shadcn/ui | Enterprise-grade React stack with strong routing, rendering, type safety, and reusable UI patterns |
| Backend | Python 3.13+, FastAPI, Pydantic v2, SQLAlchemy 2.x | Productive API development, async support, validation, and mature persistence modeling |
| Agent runtime | LangGraph | Durable workflows, checkpoints, retries, persistence, streaming, and human-in-the-loop orchestration |
| Search | Elasticsearch 9.x | Enterprise hybrid search, BM25, vector search, filtering, and operational maturity |
| Code parsing | Tree-sitter | Reliable multi-language syntax parsing and symbol extraction |
| Metadata storage | PostgreSQL | Durable transactional metadata, auditability, and strong relational modeling |
| Events | Kafka or NATS JetStream | Decoupled ingestion and workflow processing |
| Observability | OpenTelemetry, Prometheus, Grafana | Standard telemetry, metrics, dashboards, and tracing |
| Deployment | Docker, Kubernetes, Helm | Portable enterprise deployment model |
| Auth | OAuth2, OIDC, JWT | Enterprise SSO compatibility and standard authorization model |
| LLM providers | Provider-agnostic OpenAI-compatible adapters | Reduces lock-in and supports internal enterprise LLMs |
| Embeddings | Internal REST API, OpenAI embeddings, local embeddings | Supports enterprise privacy, cost control, and offline/local deployments |

---

## 15. MVP Scope

MVP includes:

- OIDC login
- Tenant-aware RBAC
- PDF ingestion
- Markdown ingestion
- TXT ingestion
- GitLab repository ingestion
- Local repository ingestion
- Elasticsearch hybrid search
- Basic reranking
- Citation generation
- Chat interface
- LangGraph agent workflow
- Admin source management
- Audit logging
- OpenTelemetry traces
- Prometheus metrics
- Docker Compose for local development
- Kubernetes Helm baseline

Deferred from MVP:

- SharePoint connector
- Jira connector
- Advanced workflow marketplace
- Fine-tuned rerankers
- Multi-region disaster recovery
- Full data loss prevention integration
- Advanced cost optimization

---

## 16. Production Roadmap

### Phase 1: Platform Foundation

- Service skeletons
- Authentication
- Metadata service
- Ingestion baseline
- Retrieval baseline
- Observability baseline
- CI/CD foundation

### Phase 2: Enterprise RAG

- Hybrid search
- Reranking
- Context compression
- Citations
- Document ACL enforcement
- Chat UX

### Phase 3: Code Intelligence

- GitLab integration
- Tree-sitter parsing
- Symbol graph
- Code search
- Developer onboarding workflows

### Phase 4: Agentic Workflows

- LangGraph agents
- Checkpointing
- Retries
- Human approval
- Agent execution traces
- Workflow governance

### Phase 5: Enterprise Hardening

- High availability
- Disaster recovery
- Policy engine
- Secrets management
- SLOs
- Load testing
- Security certification
- Cost controls

---

## 17. Risks And Mitigations

| Risk | Mitigation |
|---|---|
| Poor retrieval quality | Hybrid search, reranking, evaluation datasets, and relevance feedback |
| Unauthorized data leakage | Tenant isolation, ACL filters before retrieval, and policy checks before generation |
| LLM vendor lock-in | Provider-agnostic LLM and embedding ports |
| Agent unpredictability | LangGraph state machine, bounded tools, checkpoints, and approvals |
| Ingestion failures | Event-driven retries, dead-letter queues, and resumable jobs |
| Search index drift | Index versioning, reindex pipelines, and checksum validation |
| Cost growth | Token budgets, caching, model routing, and telemetry-based optimization |
| Prompt injection | Source trust scoring, tool allowlists, and output validation |
| Code parsing complexity | Tree-sitter per-language adapters and fallback text indexing |
| Enterprise rollout friction | SSO first, audit first, admin controls first, and phased source onboarding |

---

## Reference Sources

- Next.js official blog: https://nextjs.org/blog
- React official blog: https://react.dev/blog
- Elasticsearch official release notes: https://www.elastic.co/docs/release-notes/elasticsearch
- LangGraph official overview: https://docs.langchain.com/oss/python/langgraph/overview

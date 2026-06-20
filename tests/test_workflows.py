import asyncio
from typing import Any

from knowledgemesh.core.config import Settings
from knowledgemesh.workflows.application.agents import (
    QueryUnderstandingAgent,
    ResponseAgent,
    RetrievalPlanner,
    SummarizationAgent,
)
from knowledgemesh.workflows.domain.models import (
    AgentName,
    KnowledgeMeshWorkflowRequest,
)
from knowledgemesh.workflows.infrastructure.langgraph_workflow import (
    KnowledgeMeshLangGraphWorkflow,
)


def test_query_understanding_detects_code_intent() -> None:
    asyncio.run(_test_query_understanding_detects_code_intent())


async def _test_query_understanding_detects_code_intent() -> None:
    request = KnowledgeMeshWorkflowRequest(
        tenant_id="tenant-a",
        query="Which API route calls the repository service?",
    )

    update = await QueryUnderstandingAgent()({"request": request.model_dump(mode="json")})

    assert update["understood_query"]["intent"] == "api_lookup"
    assert update["understood_query"]["needs_code"] is True
    assert "route" in update["understood_query"]["keywords"]


def test_retrieval_planner_builds_search_request() -> None:
    asyncio.run(_test_retrieval_planner_builds_search_request())


async def _test_retrieval_planner_builds_search_request() -> None:
    request = KnowledgeMeshWorkflowRequest(
        tenant_id="tenant-a",
        query="Explain incident runbooks",
        acl_subjects=["group:sre"],
        tags=["runbook"],
        include_code=False,
    )

    update = await RetrievalPlanner()(
        {
            "request": request.model_dump(mode="json"),
            "query": request.query,
            "understood_query": {"keywords": ["incident"], "needs_code": False},
        }
    )

    search = update["retrieval_plan"]["search"]
    assert search["filters"]["tenant_id"] == "tenant-a"
    assert search["filters"]["acl_subjects"] == ["group:sre"]
    assert search["filters"]["tags"] == ["runbook"]
    assert update["retrieval_plan"]["include_code"] is False


def test_summary_and_response_agents_compose_answer() -> None:
    asyncio.run(_test_summary_and_response_agents_compose_answer())


async def _test_summary_and_response_agents_compose_answer() -> None:
    request = KnowledgeMeshWorkflowRequest(tenant_id="tenant-a", query="Explain API routes")
    state: dict[str, Any] = {
        "request": request.model_dump(mode="json"),
        "retrieval_context": {
            "chunks": [{"content": "Runbooks describe operational recovery."}],
        },
        "code_evidence": [
            {
                "entity_type": "api_mapping",
                "repository_id": "repo-a",
                "path": "app/api.py",
                "route": "/health",
                "method": "GET",
            }
        ],
        "citations": [{"chunk_id": "chunk-a"}],
    }

    state.update(await SummarizationAgent()(state))
    state.update(await ResponseAgent()(state))

    assert "Runbooks describe operational recovery." in state["summary"]
    assert "Used 1 knowledge citation(s) and 1 code intelligence result(s)." in state["answer"]


def test_workflow_retry_wrapper_retries_failed_agent() -> None:
    asyncio.run(_test_workflow_retry_wrapper_retries_failed_agent())


async def _test_workflow_retry_wrapper_retries_failed_agent() -> None:
    attempts = {"count": 0}

    async def flaky_agent(state: dict[str, Any]) -> dict[str, Any]:
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise RuntimeError("temporary failure")
        return {"answer": "ok"}

    workflow = KnowledgeMeshLangGraphWorkflow(
        settings=Settings(workflow_max_retries=2),
        agents={AgentName.RESPONSE: flaky_agent},
    )

    update = await workflow._run_with_retries(AgentName.RESPONSE, {"traces": []})

    assert update["answer"] == "ok"
    assert update["retry_counts"]["response"] == 1
    assert update["traces"][0]["attempts"] == 2

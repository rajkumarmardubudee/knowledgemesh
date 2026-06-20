from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError
from knowledgemesh.workflows.domain.models import AgentName, KnowledgeMeshWorkflowState


AgentCallable = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class KnowledgeMeshLangGraphWorkflow:
    def __init__(
        self,
        *,
        settings: Settings,
        agents: dict[AgentName, AgentCallable],
    ) -> None:
        self._settings = settings
        self._agents = agents
        self._compiled_graph: Any | None = None

    async def ainvoke(
        self,
        state: KnowledgeMeshWorkflowState,
        *,
        thread_id: str,
    ) -> KnowledgeMeshWorkflowState:
        graph = self._compile()
        config = {"configurable": {"thread_id": thread_id}}
        return await graph.ainvoke(state, config=config)

    def _compile(self) -> Any:
        if self._compiled_graph is not None:
            return self._compiled_graph

        try:
            from langgraph.graph import END, StateGraph
        except ImportError as exc:
            raise ApiError(
                code="langgraph_not_installed",
                message="Install the langgraph dependency to run KnowledgeMesh workflows.",
                status_code=500,
            ) from exc

        workflow = StateGraph(KnowledgeMeshWorkflowState)
        workflow.add_node(
            AgentName.QUERY_UNDERSTANDING.value,
            self._node(AgentName.QUERY_UNDERSTANDING),
        )
        workflow.add_node(
            AgentName.RETRIEVAL_PLANNER.value,
            self._node(AgentName.RETRIEVAL_PLANNER),
        )
        workflow.add_node(
            AgentName.KNOWLEDGE_RETRIEVER.value,
            self._node(AgentName.KNOWLEDGE_RETRIEVER),
        )
        workflow.add_node(
            AgentName.CODE_INTELLIGENCE.value,
            self._node(AgentName.CODE_INTELLIGENCE),
        )
        workflow.add_node(AgentName.SUMMARIZATION.value, self._node(AgentName.SUMMARIZATION))
        workflow.add_node(AgentName.RESPONSE.value, self._node(AgentName.RESPONSE))

        workflow.set_entry_point(AgentName.QUERY_UNDERSTANDING.value)
        workflow.add_edge(AgentName.QUERY_UNDERSTANDING.value, AgentName.RETRIEVAL_PLANNER.value)
        workflow.add_edge(AgentName.RETRIEVAL_PLANNER.value, AgentName.KNOWLEDGE_RETRIEVER.value)
        workflow.add_edge(AgentName.KNOWLEDGE_RETRIEVER.value, AgentName.CODE_INTELLIGENCE.value)
        workflow.add_edge(AgentName.CODE_INTELLIGENCE.value, AgentName.SUMMARIZATION.value)
        workflow.add_edge(AgentName.SUMMARIZATION.value, AgentName.RESPONSE.value)
        workflow.add_edge(AgentName.RESPONSE.value, END)

        self._compiled_graph = workflow.compile(checkpointer=self._checkpointer())
        return self._compiled_graph

    def _checkpointer(self) -> Any | None:
        if not self._settings.workflow_checkpoint_enabled:
            return None

        try:
            from langgraph.checkpoint.memory import MemorySaver

            return MemorySaver()
        except ImportError:
            try:
                from langgraph.checkpoint.memory import InMemorySaver

                return InMemorySaver()
            except ImportError:
                return None

    def _node(self, agent_name: AgentName) -> AgentCallable:
        async def run(state: dict[str, Any]) -> dict[str, Any]:
            return await self._run_with_retries(agent_name, state)

        return run

    async def _run_with_retries(
        self,
        agent_name: AgentName,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        attempts = 0
        max_attempts = max(self._settings.workflow_max_retries + 1, 1)
        started_at = datetime.now(tz=UTC)
        last_error: Exception | None = None

        while attempts < max_attempts:
            attempts += 1
            try:
                with self._start_span(agent_name, attempts):
                    update = await self._agents[agent_name](state)
                return self._with_trace(
                    state=state,
                    update=update,
                    agent_name=agent_name,
                    attempts=attempts,
                    started_at=started_at,
                    status="completed",
                )
            except Exception as exc:
                last_error = exc

        error = f"{agent_name.value} failed after {attempts} attempt(s): {last_error}"
        update = {"errors": [*state.get("errors", []), error]}
        return self._with_trace(
            state=state,
            update=update,
            agent_name=agent_name,
            attempts=attempts,
            started_at=started_at,
            status="failed",
            error=str(last_error),
        )

    def _with_trace(
        self,
        *,
        state: dict[str, Any],
        update: dict[str, Any],
        agent_name: AgentName,
        attempts: int,
        started_at: datetime,
        status: str,
        error: str | None = None,
    ) -> dict[str, Any]:
        trace = {
            "agent": agent_name.value,
            "attempts": attempts,
            "started_at": started_at.isoformat(),
            "finished_at": datetime.now(tz=UTC).isoformat(),
            "status": status,
            "error": error,
        }
        retry_counts = {**state.get("retry_counts", {}), agent_name.value: attempts - 1}
        return {
            **update,
            "retry_counts": retry_counts,
            "traces": [*state.get("traces", []), trace],
        }

    def _start_span(self, agent_name: AgentName, attempt: int) -> Any:
        try:
            from opentelemetry import trace
        except ImportError:
            return _NoopSpan()

        tracer = trace.get_tracer("knowledgemesh.workflows")
        span = tracer.start_as_current_span(f"workflow.{agent_name.value}")
        span.__enter__()
        current = trace.get_current_span()
        current.set_attribute("km.workflow.agent", agent_name.value)
        current.set_attribute("km.workflow.attempt", attempt)
        return _SpanContext(span)


class _NoopSpan:
    def __enter__(self) -> "_NoopSpan":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        return None


class _SpanContext:
    def __init__(self, span: Any) -> None:
        self._span = span

    def __enter__(self) -> Any:
        return self._span

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self._span.__exit__(exc_type, exc, traceback)

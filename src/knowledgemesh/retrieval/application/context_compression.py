import re
from collections import Counter

from knowledgemesh.retrieval.domain.models import (
    CompressedContextChunk,
    CompressionStrategy,
    SearchHit,
)


class ContextCompressor:
    def compress(
        self,
        *,
        query: str,
        ranked_hits: list[tuple[SearchHit, float]],
        max_context_chars: int,
        max_chunk_chars: int,
        strategy: CompressionStrategy,
    ) -> list[CompressedContextChunk]:
        chunks: list[CompressedContextChunk] = []
        used_chars = 0

        for ordinal, (hit, rerank_score) in enumerate(ranked_hits, start=1):
            citation_id = f"C{ordinal}"
            content = self._compress_hit(
                query=query,
                content=hit.content,
                max_chars=max_chunk_chars,
                strategy=strategy,
            )
            if not content:
                continue
            if used_chars + len(content) > max_context_chars:
                remaining = max_context_chars - used_chars
                if remaining < 200:
                    break
                content = content[:remaining].rstrip()

            chunks.append(
                CompressedContextChunk(
                    citation_id=citation_id,
                    document_id=hit.document_id,
                    chunk_id=hit.chunk_id,
                    content=content,
                    original_score=hit.score,
                    rerank_score=rerank_score,
                    title=hit.title,
                )
            )
            used_chars += len(content)

        return chunks

    def build_context(self, chunks: list[CompressedContextChunk]) -> str:
        return "\n\n".join(
            f"[{chunk.citation_id}] {chunk.title or chunk.document_id}\n{chunk.content}"
            for chunk in chunks
        )

    def _compress_hit(
        self,
        *,
        query: str,
        content: str,
        max_chars: int,
        strategy: CompressionStrategy,
    ) -> str:
        if strategy == CompressionStrategy.NONE or len(content) <= max_chars:
            return content[:max_chars].rstrip()

        query_terms = self._terms(query)
        sentences = self._sentences(content)
        if not sentences:
            return content[:max_chars].rstrip()

        scored = [
            (sentence, self._sentence_score(sentence, query_terms), index)
            for index, sentence in enumerate(sentences)
        ]
        relevant = [item for item in scored if item[1] > 0]
        candidates = relevant or scored
        selected = sorted(
            sorted(candidates, key=lambda item: item[1], reverse=True)[:4],
            key=lambda item: item[2],
        )

        compressed = ""
        for sentence, _score, _index in selected:
            candidate = f"{compressed} {sentence}".strip()
            if len(candidate) > max_chars:
                break
            compressed = candidate

        return compressed or content[:max_chars].rstrip()

    def _sentences(self, text: str) -> list[str]:
        return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]

    def _terms(self, text: str) -> Counter[str]:
        return Counter(re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", text.lower()))

    def _sentence_score(self, sentence: str, query_terms: Counter[str]) -> float:
        if not query_terms:
            return 0.0
        sentence_terms = self._terms(sentence)
        overlap = sum(min(query_terms[term], sentence_terms[term]) for term in query_terms)
        return overlap / max(sum(query_terms.values()), 1)

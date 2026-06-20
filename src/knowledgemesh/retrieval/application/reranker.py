import math
import re
from collections import Counter

from knowledgemesh.retrieval.domain.models import RerankStrategy, SearchHit


class RetrievalReranker:
    def rerank(
        self,
        *,
        query: str,
        hits: list[SearchHit],
        strategy: RerankStrategy,
    ) -> list[tuple[SearchHit, float]]:
        if strategy == RerankStrategy.NONE:
            return [(hit, hit.score) for hit in hits]
        if strategy == RerankStrategy.RECIPROCAL_RANK_FUSION:
            return self._reciprocal_rank_fusion(query=query, hits=hits)
        return self._keyword_overlap(query=query, hits=hits)

    def _keyword_overlap(
        self,
        *,
        query: str,
        hits: list[SearchHit],
    ) -> list[tuple[SearchHit, float]]:
        query_terms = self._terms(query)
        if not query_terms:
            return [(hit, hit.score) for hit in hits]

        max_score = max((hit.score for hit in hits), default=1.0) or 1.0
        ranked: list[tuple[SearchHit, float]] = []
        for hit in hits:
            hit_terms = self._terms(" ".join([hit.title or "", hit.content]))
            overlap = sum(min(query_terms[term], hit_terms[term]) for term in query_terms)
            coverage = overlap / max(sum(query_terms.values()), 1)
            normalized_search_score = hit.score / max_score
            rerank_score = (0.5 * normalized_search_score) + (0.5 * coverage)
            ranked.append((hit, rerank_score))

        return sorted(ranked, key=lambda item: item[1], reverse=True)

    def _reciprocal_rank_fusion(
        self,
        *,
        query: str,
        hits: list[SearchHit],
    ) -> list[tuple[SearchHit, float]]:
        keyword_ranked = self._keyword_overlap(query=query, hits=hits)
        keyword_positions = {
            hit.chunk_id: rank for rank, (hit, _score) in enumerate(keyword_ranked, 1)
        }

        fused: list[tuple[SearchHit, float]] = []
        for search_rank, hit in enumerate(hits, 1):
            keyword_rank = keyword_positions.get(hit.chunk_id, search_rank)
            score = (1 / (60 + search_rank)) + (1 / (60 + keyword_rank))
            fused.append((hit, score * math.log1p(max(hit.score, 0.0) + 1)))

        return sorted(fused, key=lambda item: item[1], reverse=True)

    def _terms(self, text: str) -> Counter[str]:
        ignored = {"the", "and", "for", "with", "from", "that", "this", "how", "what"}
        terms = re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", text.lower())
        return Counter(term for term in terms if term not in ignored)

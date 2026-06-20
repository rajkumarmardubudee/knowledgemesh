from knowledgemesh.retrieval.domain.models import Citation, CompressedContextChunk, SearchHit


class CitationGenerator:
    def generate(
        self,
        *,
        compressed_chunks: list[CompressedContextChunk],
        hits: list[SearchHit],
    ) -> list[Citation]:
        hit_by_chunk_id = {hit.chunk_id: hit for hit in hits}
        citations: list[Citation] = []

        for chunk in compressed_chunks:
            hit = hit_by_chunk_id[chunk.chunk_id]
            citations.append(
                Citation(
                    citation_id=chunk.citation_id,
                    document_id=hit.document_id,
                    chunk_id=hit.chunk_id,
                    title=hit.title,
                    citation_url=hit.citation_url,
                    source_id=hit.source_id,
                    source_type=hit.source_type,
                    score=chunk.rerank_score,
                    metadata=hit.metadata,
                )
            )

        return citations

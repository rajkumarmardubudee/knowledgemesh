export type SearchMode = "bm25" | "vector" | "hybrid";

export type MetadataFilter = {
  tenant_id: string;
  acl_subjects?: string[];
  source_ids?: string[];
  document_ids?: string[];
  source_types?: string[];
  tags?: string[];
  classifications?: string[];
  metadata?: Record<string, string | number | boolean>;
};

export type Citation = {
  citation_id: string;
  document_id: string;
  chunk_id: string;
  title?: string | null;
  citation_url?: string | null;
  source_id?: string | null;
  source_type?: string | null;
  score: number;
  metadata?: Record<string, unknown>;
};

export type RagPipelineRequest = {
  query: string;
  filters: MetadataFilter;
  mode: SearchMode;
  size?: number;
  candidate_size?: number;
  rerank_strategy?: "none" | "keyword_overlap" | "reciprocal_rank_fusion";
  compression_strategy?: "none" | "extractive";
  max_context_chars?: number;
  max_chunk_chars?: number;
  include_raw_hits?: boolean;
};

export type RagPipelineResponse = {
  query: string;
  mode: SearchMode;
  total_candidates: number;
  returned_chunks: number;
  context: string;
  citations: Citation[];
  took_ms?: number | null;
};

export type IngestDocumentRequest = {
  tenant_id: string;
  document_id?: string;
  source_id?: string;
  source_type?: string;
  filename: string;
  format: "txt" | "markdown" | "pdf" | "docx";
  content_base64: string;
  acl_subjects?: string[];
  tags?: string[];
  classification?: string;
  citation_url?: string;
  metadata?: Record<string, unknown>;
};

export type IngestionResult = {
  status: "completed" | "failed";
  tenant_id: string;
  document_id: string;
  filename: string;
  format: "txt" | "markdown" | "pdf" | "docx";
  chunks_indexed: number;
  metadata?: Record<string, unknown>;
  started_at: string;
  completed_at: string;
};

export type HealthResponse = {
  status: string;
  service: string;
  version: string;
};

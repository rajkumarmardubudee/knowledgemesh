import { appConfig } from "@/lib/config/env";
import type {
  HealthResponse,
  IngestDocumentRequest,
  IngestionResult,
  RagPipelineRequest,
  RagPipelineResponse
} from "@/lib/api/types";

type RequestOptions = {
  signal?: AbortSignal;
};

async function request<T>(
  path: string,
  init: RequestInit = {},
  options: RequestOptions = {}
): Promise<T> {
  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    ...init,
    signal: options.signal,
    headers: {
      "content-type": "application/json",
      ...init.headers
    },
    cache: "no-store"
  });

  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Request failed with status ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export const kmApi = {
  health(options?: RequestOptions) {
    return request<HealthResponse>("/api/v1/health", {}, options);
  },
  rag(payload: RagPipelineRequest, options?: RequestOptions) {
    return request<RagPipelineResponse>(
      "/api/v1/retrieval/rag",
      {
        method: "POST",
        body: JSON.stringify(payload)
      },
      options
    );
  },
  ingest(payload: IngestDocumentRequest, options?: RequestOptions) {
    return request<IngestionResult>(
      "/api/v1/ingestion/documents",
      {
        method: "POST",
        body: JSON.stringify(payload)
      },
      options
    );
  }
};

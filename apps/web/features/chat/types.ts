import type { Citation, SearchMode } from "@/lib/api/types";

export type ChatRole = "user" | "assistant";

export type ChatMessage = {
  id: string;
  role: ChatRole;
  content: string;
  citations?: Citation[];
  createdAt: string;
};

export type Conversation = {
  id: string;
  title: string;
  mode: SearchMode;
  messages: ChatMessage[];
  updatedAt: string;
};

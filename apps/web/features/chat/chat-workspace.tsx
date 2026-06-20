"use client";

import { Send, SlidersHorizontal } from "lucide-react";
import { useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { kmApi } from "@/lib/api/client";
import type { SearchMode } from "@/lib/api/types";
import { ConversationHistory } from "@/features/chat/conversation-history";
import { MessageList } from "@/features/chat/message-list";
import type { ChatMessage, Conversation } from "@/features/chat/types";

const now = () => new Date().toISOString();

const initialConversations: Conversation[] = [
  {
    id: "conv-1",
    title: "Incident runbook retrieval",
    mode: "hybrid",
    updatedAt: now(),
    messages: [
      {
        id: "msg-1",
        role: "assistant",
        content: "Ask a question across indexed documents and code. Responses include citations.",
        createdAt: now()
      }
    ]
  }
];

export function ChatWorkspace() {
  const [conversations, setConversations] = useState(initialConversations);
  const [activeId, setActiveId] = useState(initialConversations[0].id);
  const [prompt, setPrompt] = useState("");
  const [tenantId, setTenantId] = useState("tenant-a");
  const [tags, setTags] = useState("incident,runbook");
  const [mode, setMode] = useState<SearchMode>("hybrid");
  const [isPending, setIsPending] = useState(false);

  const active = useMemo(
    () => conversations.find((conversation) => conversation.id === activeId) ?? conversations[0],
    [activeId, conversations]
  );

  function createConversation() {
    const id = crypto.randomUUID();
    const conversation: Conversation = {
      id,
      title: "New conversation",
      mode,
      messages: [],
      updatedAt: now()
    };
    setConversations((current) => [conversation, ...current]);
    setActiveId(id);
  }

  function appendMessages(id: string, messages: ChatMessage[], title?: string) {
    setConversations((current) =>
      current.map((conversation) =>
        conversation.id === id
          ? {
              ...conversation,
              title: title ?? conversation.title,
              mode,
              messages: [...conversation.messages, ...messages],
              updatedAt: now()
            }
          : conversation
      )
    );
  }

  async function submit() {
    const trimmed = prompt.trim();
    if (!trimmed || isPending) {
      return;
    }

    setPrompt("");
    setIsPending(true);
    appendMessages(
      active.id,
      [{ id: crypto.randomUUID(), role: "user", content: trimmed, createdAt: now() }],
      active.messages.length === 0 ? trimmed.slice(0, 48) : undefined
    );

    try {
      const response = await kmApi.rag({
        query: trimmed,
        mode,
        filters: {
          tenant_id: tenantId,
          tags: tags
            .split(",")
            .map((tag) => tag.trim())
            .filter(Boolean)
        },
        size: 6,
        candidate_size: 24,
        include_raw_hits: false
      });

      appendMessages(active.id, [
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: response.context || "No matching context was returned.",
          citations: response.citations,
          createdAt: now()
        }
      ]);
    } catch (error) {
      appendMessages(active.id, [
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: error instanceof Error ? error.message : "RAG request failed.",
          createdAt: now()
        }
      ]);
    } finally {
      setIsPending(false);
    }
  }

  return (
    <main className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-[320px_1fr]">
      <ConversationHistory
        activeId={active.id}
        conversations={conversations}
        onCreate={createConversation}
        onSelect={setActiveId}
      />
      <section className="flex min-h-[calc(100vh-4rem)] min-w-0 flex-col">
        <div className="flex flex-wrap items-end gap-3 border-b bg-card p-3">
          <div className="min-w-44 flex-1 space-y-1">
            <Label htmlFor="tenant">Tenant</Label>
            <Input id="tenant" onChange={(event) => setTenantId(event.target.value)} value={tenantId} />
          </div>
          <div className="min-w-56 flex-1 space-y-1">
            <Label htmlFor="tags">Tags</Label>
            <Input id="tags" onChange={(event) => setTags(event.target.value)} value={tags} />
          </div>
          <div className="min-w-40 space-y-1">
            <Label>Mode</Label>
            <Select onValueChange={(value) => setMode(value as SearchMode)} value={mode}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="hybrid">Hybrid</SelectItem>
                <SelectItem value="vector">Semantic</SelectItem>
                <SelectItem value="bm25">BM25</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <Button size="icon" variant="outline">
            <SlidersHorizontal className="h-4 w-4" />
          </Button>
        </div>
        <MessageList messages={active.messages} />
        <div className="border-t bg-card p-3">
          <div className="mx-auto flex max-w-4xl gap-3">
            <Textarea
              className="min-h-16 resize-none"
              onChange={(event) => setPrompt(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
                  void submit();
                }
              }}
              placeholder="Ask across documents, repositories, APIs, and runbooks"
              value={prompt}
            />
            <Button className="h-16 w-16 shrink-0" disabled={isPending} onClick={submit} size="icon">
              <Send className="h-5 w-5" />
            </Button>
          </div>
        </div>
      </section>
    </main>
  );
}

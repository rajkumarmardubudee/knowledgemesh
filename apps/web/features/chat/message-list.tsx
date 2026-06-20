"use client";

import { Bot, ExternalLink, User } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/features/chat/types";

export function MessageList({ messages }: { messages: ChatMessage[] }) {
  return (
    <ScrollArea className="min-h-0 flex-1 scrollbar-stable">
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-5 p-4">
        {messages.map((message) => (
          <article
            className={cn(
              "flex gap-3",
              message.role === "user" ? "justify-end" : "justify-start"
            )}
            key={message.id}
          >
            {message.role === "assistant" ? (
              <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-primary text-primary-foreground">
                <Bot className="h-4 w-4" />
              </div>
            ) : null}
            <div
              className={cn(
                "max-w-[min(760px,85vw)] rounded-lg border px-4 py-3 text-sm",
                message.role === "user" ? "bg-primary text-primary-foreground" : "bg-card"
              )}
            >
              <p className="whitespace-pre-wrap leading-6">{message.content}</p>
              {message.citations?.length ? (
                <div className="mt-4 space-y-2">
                  <div className="flex flex-wrap gap-2">
                    {message.citations.map((citation) => (
                      <Badge key={citation.citation_id} variant="outline">
                        {citation.citation_id} · {citation.title ?? citation.document_id}
                      </Badge>
                    ))}
                  </div>
                  <div className="grid gap-2">
                    {message.citations.map((citation) => (
                      <div className="rounded-md border bg-background p-3" key={citation.citation_id}>
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            <p className="truncate text-xs font-semibold">
                              [{citation.citation_id}] {citation.title ?? citation.document_id}
                            </p>
                            <p className="truncate text-xs text-muted-foreground">
                              {citation.source_type ?? "source"} · score {citation.score.toFixed(3)}
                            </p>
                          </div>
                          {citation.citation_url ? (
                            <Button asChild size="icon" variant="ghost">
                              <a href={citation.citation_url} rel="noreferrer" target="_blank">
                                <ExternalLink className="h-4 w-4" />
                              </a>
                            </Button>
                          ) : null}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
            {message.role === "user" ? (
              <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-secondary">
                <User className="h-4 w-4" />
              </div>
            ) : null}
          </article>
        ))}
      </div>
    </ScrollArea>
  );
}

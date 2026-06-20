"use client";

import { MessageSquarePlus, Search } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";
import type { Conversation } from "@/features/chat/types";

type Props = {
  conversations: Conversation[];
  activeId: string;
  onSelect: (id: string) => void;
  onCreate: () => void;
};

export function ConversationHistory({ conversations, activeId, onSelect, onCreate }: Props) {
  return (
    <div className="flex h-full min-h-0 flex-col border-r bg-card">
      <div className="space-y-3 p-3">
        <Button className="w-full justify-start" onClick={onCreate} variant="secondary">
          <MessageSquarePlus className="h-4 w-4" />
          New conversation
        </Button>
        <div className="relative">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input className="pl-9" placeholder="Filter history" />
        </div>
      </div>
      <ScrollArea className="min-h-0 flex-1 px-2 pb-3">
        <div className="space-y-1">
          {conversations.map((conversation) => (
            <button
              className={cn(
                "w-full rounded-md px-3 py-2 text-left text-sm transition-colors",
                "hover:bg-muted",
                activeId === conversation.id && "bg-muted"
              )}
              key={conversation.id}
              onClick={() => onSelect(conversation.id)}
              type="button"
            >
              <span className="block truncate font-medium">{conversation.title}</span>
              <span className="block truncate text-xs text-muted-foreground">
                {conversation.messages.length} messages · {conversation.mode}
              </span>
            </button>
          ))}
        </div>
      </ScrollArea>
    </div>
  );
}

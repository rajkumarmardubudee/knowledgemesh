"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { signOut, useSession } from "next-auth/react";
import {
  Bot,
  ChevronDown,
  DatabaseZap,
  FileUp,
  History,
  MessageSquare,
  Settings,
  ShieldCheck
} from "lucide-react";
import type { ReactNode } from "react";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger
} from "@/components/ui/dropdown-menu";
import { Separator } from "@/components/ui/separator";
import { cn } from "@/lib/utils";

const navigation = [
  { href: "/chat", label: "Chat", icon: MessageSquare },
  { href: "/uploads", label: "Uploads", icon: FileUp },
  { href: "/ingestion", label: "Ingestion", icon: DatabaseZap },
  { href: "/settings", label: "Settings", icon: Settings }
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const { data } = useSession();
  const userLabel = data?.user?.email ?? "admin@knowledgemesh.local";

  return (
    <div className="grid min-h-screen grid-cols-1 bg-background lg:grid-cols-[248px_1fr]">
      <aside className="hidden border-r bg-card lg:block">
        <div className="flex h-16 items-center gap-3 px-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Bot className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold">KnowledgeMesh</p>
            <p className="truncate text-xs text-muted-foreground">Enterprise RAG</p>
          </div>
        </div>
        <Separator />
        <nav className="space-y-1 p-3">
          {navigation.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                className={cn(
                  "flex h-10 items-center gap-3 rounded-md px-3 text-sm font-medium",
                  "text-muted-foreground hover:bg-muted hover:text-foreground",
                  active && "bg-muted text-foreground"
                )}
                href={item.href}
              >
                <Icon className="h-4 w-4" />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </nav>
        <div className="mx-3 mt-4 rounded-lg border bg-background p-3">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-primary" />
              <span className="text-sm font-medium">Tenant</span>
            </div>
            <Badge variant="secondary">prod</Badge>
          </div>
          <p className="mt-2 text-xs text-muted-foreground">ACL filtering and citations enabled.</p>
        </div>
      </aside>
      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b bg-card px-4">
          <div className="flex min-w-0 items-center gap-3">
            <History className="h-4 w-4 text-muted-foreground lg:hidden" />
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">Knowledge workspace</p>
              <p className="truncate text-xs text-muted-foreground">Chat, ingest, cite, govern</p>
            </div>
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button className="max-w-56 justify-start" variant="ghost">
                <Avatar className="h-7 w-7">
                  <AvatarFallback>{userLabel.slice(0, 2).toUpperCase()}</AvatarFallback>
                </Avatar>
                <span className="truncate text-sm">{userLabel}</span>
                <ChevronDown className="ml-auto h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
              <DropdownMenuLabel>Account</DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem asChild>
                <Link href="/settings">Settings</Link>
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => signOut({ callbackUrl: "/login" })}>
                Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </header>
        <div className="min-w-0 flex-1 pb-16 lg:pb-0">{children}</div>
        <nav className="fixed inset-x-0 bottom-0 z-30 grid h-14 grid-cols-4 border-t bg-card lg:hidden">
          {navigation.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                className={cn(
                  "flex flex-col items-center justify-center gap-1 text-xs text-muted-foreground",
                  active && "text-primary"
                )}
                href={item.href}
                key={item.href}
              >
                <Icon className="h-4 w-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </div>
    </div>
  );
}

"use client";

import { Activity, AlertTriangle, CheckCircle2, Clock3, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { kmApi } from "@/lib/api/client";

const jobs = [
  {
    id: "job-1042",
    file: "payments-runbook.md",
    source: "upload",
    status: "active",
    progress: 68,
    chunks: 42,
    owner: "group:sre"
  },
  {
    id: "job-1039",
    file: "platform-architecture.pdf",
    source: "confluence",
    status: "completed",
    progress: 100,
    chunks: 128,
    owner: "group:architecture"
  },
  {
    id: "job-1037",
    file: "legacy-export.docx",
    source: "sharepoint",
    status: "failed",
    progress: 24,
    chunks: 0,
    owner: "group:operations"
  }
];

export function IngestionStatusPage() {
  const [health, setHealth] = useState<"checking" | "ok" | "failed">("checking");

  async function refreshHealth() {
    setHealth("checking");
    try {
      await kmApi.health();
      setHealth("ok");
    } catch {
      setHealth("failed");
    }
  }

  useEffect(() => {
    void refreshHealth();
  }, []);

  return (
    <main className="flex-1 space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Ingestion status</h1>
          <p className="text-sm text-muted-foreground">Pipeline health, job progress, and failures.</p>
        </div>
        <Button onClick={refreshHealth} variant="outline">
          <RefreshCw className="h-4 w-4" />
          Refresh
        </Button>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <Metric icon={Activity} label="Backend" value={health} />
        <Metric icon={Clock3} label="Active jobs" value="1" />
        <Metric icon={CheckCircle2} label="Chunks indexed" value="170" />
      </div>
      <Tabs defaultValue="active">
        <TabsList>
          <TabsTrigger value="active">Active</TabsTrigger>
          <TabsTrigger value="completed">Completed</TabsTrigger>
          <TabsTrigger value="failed">Failed</TabsTrigger>
        </TabsList>
        {(["active", "completed", "failed"] as const).map((status) => (
          <TabsContent key={status} value={status}>
            <div className="grid gap-3">
              {jobs
                .filter((job) => job.status === status)
                .map((job) => (
                  <Card key={job.id}>
                    <CardContent className="p-4">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <h2 className="truncate text-sm font-semibold">{job.file}</h2>
                            <StatusBadge status={job.status} />
                          </div>
                          <p className="mt-1 text-xs text-muted-foreground">
                            {job.id} · {job.source} · {job.owner}
                          </p>
                        </div>
                        <p className="text-sm font-medium">{job.chunks} chunks</p>
                      </div>
                      <Progress className="mt-4" value={job.progress} />
                    </CardContent>
                  </Card>
                ))}
            </div>
          </TabsContent>
        ))}
      </Tabs>
    </main>
  );
}

function Metric({
  icon: Icon,
  label,
  value
}: {
  icon: typeof Activity;
  label: string;
  value: string;
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{label}</CardTitle>
        <Icon className="h-4 w-4 text-muted-foreground" />
      </CardHeader>
      <CardContent>
        <p className="text-2xl font-semibold">{value}</p>
      </CardContent>
    </Card>
  );
}

function StatusBadge({ status }: { status: string }) {
  if (status === "failed") {
    return (
      <Badge variant="destructive">
        <AlertTriangle className="mr-1 h-3 w-3" />
        Failed
      </Badge>
    );
  }
  if (status === "completed") {
    return <Badge variant="success">Completed</Badge>;
  }
  return <Badge variant="warning">Active</Badge>;
}

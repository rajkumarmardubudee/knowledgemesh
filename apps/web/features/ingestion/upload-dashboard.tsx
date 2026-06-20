"use client";

import { FileText, Loader2, UploadCloud } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { kmApi } from "@/lib/api/client";
import type { IngestionResult, IngestDocumentRequest } from "@/lib/api/types";

type DocumentFormat = IngestDocumentRequest["format"];

export function UploadDashboard() {
  const [tenantId, setTenantId] = useState("tenant-a");
  const [tags, setTags] = useState("runbook,ops");
  const [aclSubjects, setAclSubjects] = useState("group:sre");
  const [classification, setClassification] = useState("internal");
  const [file, setFile] = useState<File | null>(null);
  const [format, setFormat] = useState<DocumentFormat>("txt");
  const [result, setResult] = useState<IngestionResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  async function submit() {
    if (!file || isUploading) {
      return;
    }

    setIsUploading(true);
    setError(null);
    setResult(null);

    try {
      const contentBase64 = await fileToBase64(file);
      const response = await kmApi.ingest({
        tenant_id: tenantId,
        filename: file.name,
        format,
        content_base64: contentBase64,
        tags: split(tags),
        acl_subjects: split(aclSubjects),
        classification,
        metadata: {
          uploaded_from: "web",
          file_size: file.size
        }
      });
      setResult(response);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Upload failed");
    } finally {
      setIsUploading(false);
    }
  }

  return (
    <main className="flex-1 space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Upload dashboard</h1>
          <p className="text-sm text-muted-foreground">Register documents for parsing and indexing.</p>
        </div>
        <Badge variant={isUploading ? "warning" : "success"}>
          {isUploading ? "Indexing" : "Ready"}
        </Badge>
      </div>
      <div className="grid gap-4 xl:grid-cols-[1fr_360px]">
        <Card>
          <CardHeader>
            <CardTitle>Document upload</CardTitle>
            <CardDescription>Files are sent to the ingestion pipeline with ACL metadata.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <label
              className="flex min-h-48 cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed bg-muted/40 p-6 text-center"
              htmlFor="file"
            >
              <UploadCloud className="h-10 w-10 text-primary" />
              <span className="mt-3 text-sm font-medium">
                {file ? file.name : "Choose a document"}
              </span>
              <span className="mt-1 text-xs text-muted-foreground">TXT, Markdown, PDF, DOCX</span>
              <input
                className="sr-only"
                id="file"
                onChange={(event) => {
                  const selected = event.target.files?.[0] ?? null;
                  setFile(selected);
                  if (selected) {
                    setFormat(detectFormat(selected.name));
                  }
                }}
                type="file"
              />
            </label>
            {isUploading ? <Progress value={72} /> : null}
            {error ? <p className="text-sm text-destructive">{error}</p> : null}
            {result ? (
              <div className="rounded-lg border bg-background p-3 text-sm">
                <div className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-primary" />
                  <span className="font-medium">{result.filename}</span>
                  <Badge variant="success">{result.status}</Badge>
                </div>
                <p className="mt-2 text-muted-foreground">
                  {result.chunks_indexed} chunks indexed · {result.document_id}
                </p>
              </div>
            ) : null}
            <Button disabled={!file || isUploading} onClick={submit}>
              {isUploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <UploadCloud className="h-4 w-4" />}
              Submit ingestion
            </Button>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Indexing metadata</CardTitle>
            <CardDescription>Applied to chunks and retrieval filters.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Field label="Tenant" value={tenantId} onChange={setTenantId} />
            <Field label="Tags" value={tags} onChange={setTags} />
            <Field label="ACL subjects" value={aclSubjects} onChange={setAclSubjects} />
            <div className="space-y-2">
              <Label>Classification</Label>
              <Select onValueChange={setClassification} value={classification}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="public">Public</SelectItem>
                  <SelectItem value="internal">Internal</SelectItem>
                  <SelectItem value="restricted">Restricted</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Format</Label>
              <Select onValueChange={(value) => setFormat(value as DocumentFormat)} value={format}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="txt">TXT</SelectItem>
                  <SelectItem value="markdown">Markdown</SelectItem>
                  <SelectItem value="pdf">PDF</SelectItem>
                  <SelectItem value="docx">DOCX</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}

function Field({
  label,
  value,
  onChange
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <div className="space-y-2">
      <Label>{label}</Label>
      <Input onChange={(event) => onChange(event.target.value)} value={value} />
    </div>
  );
}

function split(value: string) {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

function detectFormat(filename: string): DocumentFormat {
  const lowered = filename.toLowerCase();
  if (lowered.endsWith(".md") || lowered.endsWith(".markdown")) {
    return "markdown";
  }
  if (lowered.endsWith(".pdf")) {
    return "pdf";
  }
  if (lowered.endsWith(".docx")) {
    return "docx";
  }
  return "txt";
}

function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const value = String(reader.result);
      resolve(value.includes(",") ? value.split(",", 2)[1] : value);
    };
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

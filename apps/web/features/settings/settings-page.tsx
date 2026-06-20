"use client";

import { KeyRound, Search, Shield, SlidersHorizontal } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { appConfig } from "@/lib/config/env";

export function SettingsPage() {
  const [hybridWeight, setHybridWeight] = useState("0.55");
  const [citationsRequired, setCitationsRequired] = useState(true);
  const [compressionEnabled, setCompressionEnabled] = useState(true);
  const [authMode, setAuthMode] = useState("credentials");

  return (
    <main className="flex-1 space-y-4 p-4">
      <div>
        <h1 className="text-xl font-semibold">Settings</h1>
        <p className="text-sm text-muted-foreground">Workspace controls for retrieval and access.</p>
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Search className="h-4 w-4 text-primary" />
              <CardTitle>Retrieval</CardTitle>
            </div>
            <CardDescription>Defaults used by chat and enterprise RAG requests.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Default search mode</Label>
              <Select defaultValue="hybrid">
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
            <div className="space-y-2">
              <Label htmlFor="weight">Hybrid text weight</Label>
              <Input
                id="weight"
                onChange={(event) => setHybridWeight(event.target.value)}
                value={hybridWeight}
              />
            </div>
            <Toggle
              checked={compressionEnabled}
              label="Context compression"
              onCheckedChange={setCompressionEnabled}
            />
            <Toggle
              checked={citationsRequired}
              label="Require citations"
              onCheckedChange={setCitationsRequired}
            />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-primary" />
              <CardTitle>Authentication</CardTitle>
            </div>
            <CardDescription>Session and identity-provider configuration.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Provider</Label>
              <Select onValueChange={setAuthMode} value={authMode}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="credentials">Credentials</SelectItem>
                  <SelectItem value="oidc">OIDC</SelectItem>
                  <SelectItem value="saml">SAML</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="api-url">API base URL</Label>
              <Input id="api-url" readOnly value={appConfig.apiBaseUrl} />
            </div>
            <Toggle checked label="Tenant isolation" onCheckedChange={() => undefined} />
            <Toggle checked label="ACL subject filtering" onCheckedChange={() => undefined} />
          </CardContent>
        </Card>
        <Card className="xl:col-span-2">
          <CardHeader>
            <div className="flex items-center gap-2">
              <SlidersHorizontal className="h-4 w-4 text-primary" />
              <CardTitle>Operations</CardTitle>
            </div>
            <CardDescription>Runtime controls for indexing and diagnostics.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 md:grid-cols-3">
            <Button variant="outline">
              <KeyRound className="h-4 w-4" />
              Rotate API key
            </Button>
            <Button variant="outline">Export audit log</Button>
            <Button variant="outline">Test Elasticsearch</Button>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}

function Toggle({
  checked,
  label,
  onCheckedChange
}: {
  checked: boolean;
  label: string;
  onCheckedChange: (checked: boolean) => void;
}) {
  return (
    <div className="flex items-center justify-between rounded-lg border bg-background p-3">
      <Label>{label}</Label>
      <Switch checked={checked} onCheckedChange={onCheckedChange} />
    </div>
  );
}

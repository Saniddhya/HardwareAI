"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Save, Trash2 } from "lucide-react";
import { AppHeader } from "@/components/app-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { hardwareApi } from "@/services/api";

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const { data: settings, isLoading } = useQuery({
    queryKey: ["settings"],
    queryFn: hardwareApi.getSettings,
  });

  const [ollamaUrl, setOllamaUrl] = useState("http://127.0.0.1:11434");
  const [ollamaModel, setOllamaModel] = useState("qwen2.5:7b-instruct");
  const [cacheTtl, setCacheTtl] = useState(300);
  const [allowSudo, setAllowSudo] = useState(false);
  const [offlineStrict, setOfflineStrict] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (settings) {
      setOllamaUrl(settings.ollama_base_url);
      setOllamaModel(settings.ollama_model);
      setCacheTtl(settings.hardware_cache_ttl_seconds);
      setAllowSudo(settings.allow_sudo_dmidecode);
      setOfflineStrict(settings.offline_strict);
    }
  }, [settings]);

  const updateMutation = useMutation({
    mutationFn: () =>
      hardwareApi.updateSettings({
        ollama_base_url: ollamaUrl,
        ollama_model: ollamaModel,
        hardware_cache_ttl_seconds: Number(cacheTtl),
        allow_sudo_dmidecode: allowSudo,
        offline_strict: offlineStrict,
      }),
    onSuccess: (updated) => {
      setErrorMsg(null);
      setFeedback("Settings saved locally.");
      queryClient.setQueryData(["settings"], updated);
      queryClient.invalidateQueries({ queryKey: ["health"] });
      queryClient.invalidateQueries({ queryKey: ["agent-status"] });
    },
    onError: (err: Error) => {
      setFeedback(null);
      setErrorMsg(err.message);
    },
  });

  const clearCacheMutation = useMutation({
    mutationFn: hardwareApi.clearCache,
    onSuccess: (res) => {
      setErrorMsg(null);
      setFeedback(`Cleared ${res.cleared_entries} cached hardware record(s).`);
      queryClient.invalidateQueries({ queryKey: ["hardware-summary"] });
      queryClient.invalidateQueries({ queryKey: ["hardware-details"] });
    },
  });

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <AppHeader />

      <main className="mx-auto max-w-[900px] space-y-6 px-4 py-10 sm:px-6">
        <div>
          <h1 className="text-3xl font-bold text-[#0F172A]">Settings</h1>
          <p className="mt-1 text-sm text-[#64748B]">
            Configure local Ollama connection, model selection, hardware caching, and privacy rules.
          </p>
        </div>

        {isLoading ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-[#64748B]">
              Loading settings...
            </CardContent>
          </Card>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              updateMutation.mutate();
            }}
            className="space-y-6"
          >
            {/* Local LLM & Ollama */}
            <Card>
              <CardHeader>
                <h2 className="font-semibold text-[#0F172A]">Local Model &amp; Ollama</h2>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-[#0F172A]">
                    Ollama Local Endpoint
                  </label>
                  <input
                    type="text"
                    value={ollamaUrl}
                    onChange={(e) => setOllamaUrl(e.target.value)}
                    className="mt-1.5 h-10 w-full rounded-[10px] border border-[#E2E8F0] px-3 text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-[#0F172A]">
                    Local Instruction Model
                  </label>
                  <input
                    type="text"
                    value={ollamaModel}
                    onChange={(e) => setOllamaModel(e.target.value)}
                    className="mt-1.5 h-10 w-full rounded-[10px] border border-[#E2E8F0] px-3 text-sm"
                  />
                  {settings && settings.available_models.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {settings.available_models.map((m) => (
                        <button
                          key={m}
                          type="button"
                          onClick={() => setOllamaModel(m)}
                          className="rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-0.5 text-xs hover:border-[#2563EB] cursor-pointer"
                        >
                          {m}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Agent & Privacy */}
            <Card>
              <CardHeader>
                <h2 className="font-semibold text-[#0F172A]">Agent, Cache &amp; Privacy</h2>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div>
                  <label className="block text-xs font-semibold text-[#0F172A]">
                    Hardware Cache TTL (seconds)
                  </label>
                  <input
                    type="number"
                    min={10}
                    max={86400}
                    value={cacheTtl}
                    onChange={(e) => setCacheTtl(Number(e.target.value))}
                    className="mt-1.5 h-10 w-44 rounded-[10px] border border-[#E2E8F0] px-3 text-sm"
                  />
                </div>

                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={offlineStrict}
                    onChange={(e) => setOfflineStrict(e.target.checked)}
                    className="h-4 w-4 rounded border-[#E2E8F0]"
                  />
                  <span>
                    <strong>Strict Offline Mode</strong> — Block any non-loopback LLM endpoint
                  </span>
                </label>

                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={allowSudo}
                    onChange={(e) => setAllowSudo(e.target.checked)}
                    className="h-4 w-4 rounded border-[#E2E8F0]"
                  />
                  <span>
                    <strong>Allow scoped non-interactive sudo for dmidecode</strong> (requires
                    `/etc/sudoers.d/hardwareai`)
                  </span>
                </label>
              </CardContent>
            </Card>

            {/* Cache Management & Version */}
            <Card>
              <CardHeader>
                <h2 className="font-semibold text-[#0F172A]">Cache &amp; Application Info</h2>
              </CardHeader>
              <CardContent className="flex flex-wrap items-center justify-between gap-4 text-sm">
                <div>
                  <p className="font-medium text-[#0F172A]">
                    HardwareAI Version: {settings?.app_version || "1.0.0"}
                  </p>
                  <p className="text-xs text-[#64748B]">
                    Clear cached hardware snapshots to force fresh Linux inspection.
                  </p>
                </div>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => clearCacheMutation.mutate()}
                  disabled={clearCacheMutation.isPending}
                >
                  <Trash2 className="h-4 w-4" />
                  <span>Clear Hardware Cache</span>
                </Button>
              </CardContent>
            </Card>

            {feedback && (
              <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-sm text-emerald-800">
                <CheckCircle2 className="h-4 w-4" />
                <span>{feedback}</span>
              </div>
            )}

            {errorMsg && (
              <div className="rounded-xl border border-red-200 bg-red-50 p-3.5 text-sm text-red-800">
                {errorMsg}
              </div>
            )}

            <div className="flex justify-end">
              <Button type="submit" disabled={updateMutation.isPending}>
                <Save className="h-4 w-4" />
                <span>Save Settings</span>
              </Button>
            </div>
          </form>
        )}
      </main>
    </div>
  );
}

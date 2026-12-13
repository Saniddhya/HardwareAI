"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AlertCircle,
  ArrowUpRight,
  Cpu,
  Database,
  HardDrive,
  History,
  Layers,
  Loader2,
  MemoryStick,
  MessageSquare,
  Monitor,
  Plus,
  RefreshCw,
  Send,
  Settings,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wrench,
} from "lucide-react";
import { AppHeader } from "@/components/app-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { StatusBadge } from "@/components/ui/status-badge";
import { ApiError, hardwareApi } from "@/services/api";
import { cn, formatBytes, formatDateTime } from "@/services/format";
import { useAppStore, type DashboardSection } from "@/store/useAppStore";
import type { MessageItem } from "@/types/hardware";

const SUGGESTED_QUESTIONS = [
  "What processor does my laptop have?",
  "Can I upgrade my RAM?",
  "Which GPU is installed and is it dedicated?",
  "How much storage do I have?",
  "What hardware information is unavailable?",
  "Analyze my complete laptop specifications.",
];

export default function DashboardPage() {
  const queryClient = useQueryClient();
  const {
    activeConversationId,
    activeSection,
    setActiveConversationId,
    setActiveSection,
  } = useAppStore();

  const [input, setInput] = useState("");
  const [chatError, setChatError] = useState<string | null>(null);

  const { data: summary, isLoading: summaryLoading, refetch: refetchSummary } = useQuery({
    queryKey: ["hardware-summary"],
    queryFn: () => hardwareApi.getHardwareSummary(false),
  });

  const { data: agentStatus } = useQuery({
    queryKey: ["agent-status"],
    queryFn: hardwareApi.getAgentStatus,
  });

  const { data: conversations } = useQuery({
    queryKey: ["conversations"],
    queryFn: hardwareApi.listConversations,
  });

  const { data: activeConv } = useQuery({
    queryKey: ["conversation", activeConversationId],
    queryFn: () => hardwareApi.getConversation(activeConversationId as string),
    enabled: Boolean(activeConversationId),
  });

  const refreshScanMutation = useMutation({
    mutationFn: () => hardwareApi.getHardwareSummary(true),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["hardware-summary"] });
      queryClient.invalidateQueries({ queryKey: ["hardware-details"] });
    },
  });

  const chatMutation = useMutation({
    mutationFn: (prompt: string) =>
      hardwareApi.sendChat(prompt, activeConversationId, false),
    onSuccess: (res) => {
      setChatError(null);
      setActiveConversationId(res.conversation_id);
      setInput("");
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({
        queryKey: ["conversation", res.conversation_id],
      });
    },
    onError: (err) => {
      if (err instanceof ApiError) {
        setChatError(err.message);
      } else {
        setChatError("Failed to communicate with local HardwareAI backend.");
      }
    },
  });

  const deleteConvMutation = useMutation({
    mutationFn: (id: string) => hardwareApi.deleteConversation(id),
    onSuccess: (_, deletedId) => {
      if (activeConversationId === deletedId) {
        setActiveConversationId(null);
      }
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
  });

  const handleSend = (promptText?: string) => {
    const text = (promptText ?? input).trim();
    if (!text || chatMutation.isPending) return;
    setChatError(null);
    chatMutation.mutate(text);
  };

  const overview = summary?.overview;
  const messages: MessageItem[] = activeConv?.messages || [];

  const sidebarItems: {
    id: DashboardSection;
    label: string;
    icon: React.ComponentType<{ className?: string }>;
    href?: string;
  }[] = [
    { id: "overview", label: "Overview", icon: Layers },
    { id: "assistant", label: "AI Assistant", icon: MessageSquare },
    { id: "details", label: "Hardware Details", icon: Cpu, href: "/hardware" },
    { id: "diagnostics", label: "Diagnostics", icon: Wrench, href: "/diagnostics" },
    { id: "upgrade", label: "Upgrade Advisor", icon: Sparkles },
    { id: "history", label: "Chat History", icon: History },
    { id: "settings", label: "Settings", icon: Settings, href: "/settings" },
  ];

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      <AppHeader />

      <div className="mx-auto grid max-w-[1440px] grid-cols-1 gap-5 px-4 py-6 sm:px-6 lg:grid-cols-12">
        {/* LEFT SIDEBAR */}
        <aside className="space-y-4 lg:col-span-3 xl:col-span-2">
          <Card>
            <CardContent className="p-3 space-y-1">
              {sidebarItems.map((item) => {
                const Icon = item.icon;
                const active = activeSection === item.id;
                if (item.href) {
                  return (
                    <Link
                      key={item.id}
                      href={item.href}
                      className="flex items-center justify-between rounded-[10px] px-3 py-2 text-sm font-medium text-[#64748B] hover:bg-[#F8FAFC] hover:text-[#0F172A]"
                    >
                      <span className="flex items-center gap-2.5">
                        <Icon className="h-4 w-4" />
                        <span>{item.label}</span>
                      </span>
                      <ArrowUpRight className="h-3.5 w-3.5" />
                    </Link>
                  );
                }
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setActiveSection(item.id)}
                    className={cn(
                      "flex w-full items-center gap-2.5 rounded-[10px] px-3 py-2 text-left text-sm font-medium transition-colors cursor-pointer",
                      active
                        ? "bg-[#EFF6FF] text-[#2563EB]"
                        : "text-[#64748B] hover:bg-[#F8FAFC] hover:text-[#0F172A]"
                    )}
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="py-3 px-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-[#64748B]">
                  Recent Chats
                </span>
                <button
                  type="button"
                  title="New Conversation"
                  onClick={() => {
                    setActiveConversationId(null);
                    setActiveSection("assistant");
                  }}
                  className="rounded-lg p-1 text-[#2563EB] hover:bg-blue-50 cursor-pointer"
                >
                  <Plus className="h-4 w-4" />
                </button>
              </div>
            </CardHeader>
            <CardContent className="p-2.5 space-y-1 max-h-72 overflow-y-auto">
              {conversations && conversations.length > 0 ? (
                conversations.slice(0, 8).map((c) => (
                  <div
                    key={c.id}
                    className={cn(
                      "group flex items-center justify-between rounded-[10px] px-2.5 py-2 text-xs",
                      activeConversationId === c.id
                        ? "bg-[#EFF6FF] text-[#2563EB] font-medium"
                        : "text-[#64748B] hover:bg-[#F8FAFC]"
                    )}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setActiveConversationId(c.id);
                        setActiveSection("assistant");
                      }}
                      className="truncate text-left flex-1 cursor-pointer"
                    >
                      {c.title}
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete ${c.title}`}
                      onClick={() => deleteConvMutation.mutate(c.id)}
                      className="ml-2 opacity-60 hover:opacity-100 text-red-600 cursor-pointer"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))
              ) : (
                <p className="px-2 py-3 text-xs text-[#64748B]">
                  No saved conversations yet.
                </p>
              )}
            </CardContent>
          </Card>
        </aside>

        {/* CENTRAL AREA */}
        <section className="space-y-4 lg:col-span-6 xl:col-span-7">
          {activeSection === "overview" && overview && (
            <Card>
              <CardHeader>
                <h2 className="text-lg font-semibold text-[#0F172A]">
                  System Overview Snapshot
                </h2>
              </CardHeader>
              <CardContent className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                  <span className="text-xs font-medium text-[#64748B]">Processor</span>
                  <p className="mt-1 font-semibold text-[#0F172A]">
                    {overview.cpu.model.value || "Unavailable"}
                  </p>
                  <p className="mt-1 text-xs text-[#64748B]">
                    Cores: {overview.cpu.physical_cores.value ?? "?"} physical /{" "}
                    {overview.cpu.logical_cores.value ?? "?"} logical
                  </p>
                </div>
                <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                  <span className="text-xs font-medium text-[#64748B]">Memory</span>
                  <p className="mt-1 font-semibold text-[#0F172A]">
                    {formatBytes(overview.memory_summary.total_bytes.value)}
                  </p>
                  <p className="mt-1 text-xs text-[#64748B]">
                    Slots: {overview.memory_topology.occupied_slots.value ?? "?"} /{" "}
                    {overview.memory_topology.total_slots.value ?? "?"} occupied
                  </p>
                </div>
                <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                  <span className="text-xs font-medium text-[#64748B]">Graphics</span>
                  <p className="mt-1 font-semibold text-[#0F172A]">
                    {overview.gpu.devices[0]?.name.value || "Unavailable"}
                  </p>
                  <p className="mt-1 text-xs text-[#64748B]">
                    Type: {overview.gpu.devices[0]?.classification.value || "unknown"}
                  </p>
                </div>
                <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                  <span className="text-xs font-medium text-[#64748B]">Storage</span>
                  <p className="mt-1 font-semibold text-[#0F172A]">
                    {formatBytes(overview.storage.total_capacity_bytes.value)}
                  </p>
                  <p className="mt-1 text-xs text-[#64748B]">
                    Drives detected: {overview.storage.device_count.value ?? 0}
                  </p>
                </div>
              </CardContent>
            </Card>
          )}

          {activeSection === "upgrade" && overview && (
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-semibold text-[#0F172A]">
                    Verified Upgrade Advisor
                  </h2>
                  <StatusBadge status={overview.memory_topology.overall_status} />
                </div>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4 space-y-2">
                  <h3 className="font-semibold text-[#0F172A]">RAM Upgrade Assessment</h3>
                  <p className="text-[#64748B]">
                    {overview.memory_topology.upgrade_notes.value ||
                      "Physical RAM slot topology is unavailable without privileged dmidecode access."}
                  </p>
                  <div className="grid gap-2 pt-2 sm:grid-cols-3 text-xs">
                    <div>
                      <span className="text-[#64748B]">Total Slots:</span>{" "}
                      <strong>{overview.memory_topology.total_slots.value ?? "Unavailable"}</strong>
                    </div>
                    <div>
                      <span className="text-[#64748B]">Available Slots:</span>{" "}
                      <strong>{overview.memory_topology.available_slots.value ?? "Unavailable"}</strong>
                    </div>
                    <div>
                      <span className="text-[#64748B]">Max Supported:</span>{" "}
                      <strong>{formatBytes(overview.memory_topology.max_capacity_bytes.value)}</strong>
                    </div>
                  </div>
                </div>

                <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4 space-y-2">
                  <h3 className="font-semibold text-[#0F172A]">Storage Drives Installed</h3>
                  {overview.storage.devices.length > 0 ? (
                    <ul className="space-y-1.5 text-xs text-[#64748B]">
                      {overview.storage.devices.map((d, i) => (
                        <li key={i}>
                          <strong>{d.name.value}</strong> — {d.model.value || "Unknown model"} (
                          {d.device_type.value?.toUpperCase()}, {formatBytes(d.capacity_bytes.value)})
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-[#64748B]">
                      No verified storage devices available on this host.
                    </p>
                  )}
                </div>

                <Button
                  size="sm"
                  onClick={() => {
                    setActiveSection("assistant");
                    handleSend("Can I upgrade my RAM or SSD based on my verified hardware?");
                  }}
                >
                  Ask AI Advisor for Detailed Upgrade Plan
                </Button>
              </CardContent>
            </Card>
          )}

          {activeSection === "history" && (
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-semibold text-[#0F172A]">
                    Conversation History
                  </h2>
                  <Button
                    size="sm"
                    onClick={() => {
                      setActiveConversationId(null);
                      setActiveSection("assistant");
                    }}
                  >
                    <Plus className="h-4 w-4" />
                    <span>New Chat</span>
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="space-y-2.5">
                {conversations && conversations.length > 0 ? (
                  conversations.map((c) => (
                    <div
                      key={c.id}
                      className="flex items-center justify-between rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3.5"
                    >
                      <button
                        type="button"
                        onClick={() => {
                          setActiveConversationId(c.id);
                          setActiveSection("assistant");
                        }}
                        className="text-left flex-1 cursor-pointer"
                      >
                        <p className="font-medium text-sm text-[#0F172A]">{c.title}</p>
                        <p className="text-xs text-[#64748B]">
                          {c.message_count} messages • Updated {formatDateTime(c.updated_at)}
                        </p>
                      </button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => deleteConvMutation.mutate(c.id)}
                      >
                        <Trash2 className="h-4 w-4 text-red-600" />
                      </Button>
                    </div>
                  ))
                ) : (
                  <p className="text-sm text-[#64748B]">No conversation history stored.</p>
                )}
              </CardContent>
            </Card>
          )}

          {/* CONVERSATIONAL AI WORKSPACE */}
          <Card className="flex flex-col min-h-[600px]">
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-5 w-5 text-[#2563EB]" />
                  <div>
                    <h1 className="font-semibold text-[#0F172A]">
                      HardwareAI Conversational Assistant
                    </h1>
                    <p className="text-xs text-[#64748B]">
                      Answers strictly from verified Linux tool outputs via local Ollama.
                    </p>
                  </div>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setActiveConversationId(null)}
                >
                  <Plus className="h-3.5 w-3.5" />
                  <span>New Session</span>
                </Button>
              </div>
            </CardHeader>

            <CardContent className="flex-1 flex flex-col justify-between gap-4">
              {/* Message Feed */}
              <div className="space-y-4 overflow-y-auto max-h-[520px] pr-1">
                {messages.length === 0 ? (
                  <div className="space-y-5 py-6">
                    <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4 text-sm text-[#64748B]">
                      Ask a question about your laptop&apos;s CPU, RAM slots, upgradeability,
                      GPU, storage drives, motherboard, or missing permissions.
                    </div>
                    <div>
                      <p className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-[#64748B]">
                        Suggested Questions
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {SUGGESTED_QUESTIONS.map((q) => (
                          <button
                            key={q}
                            type="button"
                            onClick={() => handleSend(q)}
                            className="rounded-xl border border-[#E2E8F0] bg-[#FFFFFF] px-3 py-2 text-xs font-medium text-[#0F172A] hover:border-[#2563EB] hover:text-[#2563EB] transition-colors cursor-pointer"
                          >
                            {q}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : (
                  messages.map((m) => (
                    <div
                      key={m.id}
                      className={cn(
                        "rounded-xl p-4 text-sm",
                        m.role === "user"
                          ? "ml-auto max-w-[85%] bg-[#2563EB] text-white"
                          : "border border-[#E2E8F0] bg-[#F8FAFC] text-[#0F172A]"
                      )}
                    >
                      <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>

                      {m.role === "assistant" && m.tool_executions.length > 0 && (
                        <div className="mt-3 border-t border-[#E2E8F0] pt-3 space-y-2">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                              Tools:
                            </span>
                            {m.tool_executions.map((t, idx) => (
                              <span
                                key={`${t.tool_name}-${idx}`}
                                className="inline-flex items-center gap-1 rounded-full border border-[#E2E8F0] bg-[#FFFFFF] px-2.5 py-0.5 font-mono text-[11px] text-[#0F172A]"
                              >
                                <span>{t.tool_name}</span>
                                <StatusBadge status={t.status} />
                              </span>
                            ))}
                          </div>

                          {m.verified_facts.length > 0 && (
                            <details className="rounded-lg border border-[#E2E8F0] bg-[#FFFFFF] p-2.5 text-xs">
                              <summary className="cursor-pointer font-medium text-[#2563EB]">
                                Verified Facts ({m.verified_facts.length})
                              </summary>
                              <div className="mt-2 space-y-1.5 max-h-48 overflow-y-auto">
                                {m.verified_facts.map((fact, idx) => (
                                  <div
                                    key={idx}
                                    className="flex flex-wrap justify-between gap-2 border-b border-slate-100 pb-1 last:border-none"
                                  >
                                    <span className="font-medium text-[#0F172A]">
                                      {fact.category} · {fact.label}
                                    </span>
                                    <span className="text-[#64748B]">
                                      {fact.value}{" "}
                                      <em className="text-[10px]">[{fact.source}]</em>
                                    </span>
                                  </div>
                                ))}
                              </div>
                            </details>
                          )}

                          {m.limitations.length > 0 && (
                            <details className="rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900">
                              <summary className="cursor-pointer font-medium">
                                Limitations &amp; Unavailable Data ({m.limitations.length})
                              </summary>
                              <ul className="mt-1.5 list-disc space-y-1 pl-4">
                                {m.limitations.map((lim, idx) => (
                                  <li key={idx}>{lim}</li>
                                ))}
                              </ul>
                            </details>
                          )}
                        </div>
                      )}
                    </div>
                  ))
                )}

                {chatMutation.isPending && (
                  <div className="flex items-center gap-2 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4 text-sm text-[#64748B]">
                    <Loader2 className="h-4 w-4 animate-spin text-[#2563EB]" />
                    <span>Running verified hardware tools and querying local Ollama...</span>
                  </div>
                )}
              </div>

              {/* Error Banner */}
              {chatError && (
                <div className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-3.5 text-xs text-red-800">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <div>
                    <p className="font-semibold">Local AI Error</p>
                    <p>{chatError}</p>
                  </div>
                </div>
              )}

              {/* Message Input */}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  handleSend();
                }}
                className="flex items-center gap-2 border-t border-[#E2E8F0] pt-4"
              >
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Ask about your CPU, RAM upgradeability, GPU, storage, or Linux OS..."
                  aria-label="Hardware question input"
                  className="h-11 flex-1 rounded-[12px] border border-[#E2E8F0] bg-[#FFFFFF] px-4 text-sm text-[#0F172A] placeholder:text-[#64748B] focus:border-[#2563EB] focus:outline-none"
                />
                <Button
                  type="submit"
                  disabled={!input.trim() || chatMutation.isPending}
                >
                  <Send className="h-4 w-4" />
                  <span>Ask</span>
                </Button>
              </form>
            </CardContent>
          </Card>
        </section>

        {/* RIGHT PANEL — LIVE HARDWARE SUMMARY */}
        <aside className="space-y-4 lg:col-span-3">
          <Card>
            <CardHeader className="py-3.5 px-4">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm text-[#0F172A]">
                  System Hardware
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => refreshScanMutation.mutate()}
                  disabled={refreshScanMutation.isPending}
                  title="Refresh hardware snapshot"
                >
                  <RefreshCw
                    className={`h-3.5 w-3.5 ${
                      refreshScanMutation.isPending ? "animate-spin" : ""
                    }`}
                  />
                </Button>
              </div>
            </CardHeader>
            <CardContent className="p-4 space-y-3 text-xs">
              {summaryLoading ? (
                <p className="text-[#64748B]">Loading hardware snapshot...</p>
              ) : overview ? (
                <>
                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-semibold text-[#0F172A]">
                        <Cpu className="h-3.5 w-3.5 text-[#2563EB]" /> CPU
                      </span>
                      <StatusBadge status={overview.cpu.overall_status} />
                    </div>
                    <p className="mt-1 text-[#0F172A]">
                      {overview.cpu.model.value || "Unavailable"}
                    </p>
                  </div>

                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-semibold text-[#0F172A]">
                        <MemoryStick className="h-3.5 w-3.5 text-[#2563EB]" /> RAM
                      </span>
                      <StatusBadge status={overview.memory_summary.overall_status} />
                    </div>
                    <p className="mt-1 text-[#0F172A]">
                      {formatBytes(overview.memory_summary.total_bytes.value)}
                    </p>
                    <p className="text-[#64748B]">
                      Available OS: {formatBytes(overview.memory_summary.available_bytes.value)}
                    </p>
                  </div>

                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-semibold text-[#0F172A]">
                        <Monitor className="h-3.5 w-3.5 text-[#2563EB]" /> GPU
                      </span>
                      <StatusBadge status={overview.gpu.overall_status} />
                    </div>
                    <p className="mt-1 text-[#0F172A]">
                      {overview.gpu.devices[0]?.name.value || "Unavailable"}
                    </p>
                  </div>

                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-semibold text-[#0F172A]">
                        <HardDrive className="h-3.5 w-3.5 text-[#2563EB]" /> Storage
                      </span>
                      <StatusBadge status={overview.storage.overall_status} />
                    </div>
                    <p className="mt-1 text-[#0F172A]">
                      {formatBytes(overview.storage.total_capacity_bytes.value)}
                    </p>
                  </div>

                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-semibold text-[#0F172A]">
                        <Database className="h-3.5 w-3.5 text-[#2563EB]" /> Motherboard
                      </span>
                      <StatusBadge status={overview.motherboard.overall_status} />
                    </div>
                    <p className="mt-1 text-[#0F172A]">
                      {overview.motherboard.product_name.value ||
                        overview.motherboard.manufacturer.value ||
                        "Unavailable"}
                    </p>
                  </div>

                  <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-semibold text-[#0F172A]">
                        <Activity className="h-3.5 w-3.5 text-[#2563EB]" /> OS &amp; Agent
                      </span>
                      <StatusBadge
                        status={agentStatus?.agent_connected ? "verified" : "unavailable"}
                        label={agentStatus?.agent_connected ? "Connected" : "Offline"}
                      />
                    </div>
                    <p className="mt-1 text-[#0F172A]">
                      {overview.os.distro_name.value || "Unknown OS"}
                    </p>
                    <p className="mt-1 text-[#64748B]">
                      Last scan: {formatDateTime(summary?.last_scan_at || overview.collected_at)}
                    </p>
                  </div>
                </>
              ) : (
                <Button size="sm" onClick={() => refetchSummary()}>
                  Load Hardware Summary
                </Button>
              )}
            </CardContent>
          </Card>
        </aside>
      </div>
    </div>
  );
}

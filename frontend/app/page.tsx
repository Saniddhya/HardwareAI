import Link from "next/link";
import {
  ArrowRight,
  Cpu,
  HardDrive,
  Lock,
  ShieldCheck,
  Terminal,
  WifiOff,
} from "lucide-react";
import { AppHeader } from "@/components/app-header";
import { Card, CardContent } from "@/components/ui/card";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      <AppHeader />

      <main className="mx-auto max-w-[1200px] px-4 py-12 sm:px-6 lg:py-16">
        {/* Hero Section */}
        <section className="grid gap-10 lg:grid-cols-2 lg:items-center">
          <div className="space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-3.5 py-1 text-xs font-semibold text-[#2563EB]">
              <WifiOff className="h-3.5 w-3.5" />
              <span>100% Offline-First Linux Hardware Intelligence</span>
            </div>

            <h1 className="text-4xl font-bold tracking-tight text-[#0F172A] sm:text-5xl">
              Ask real questions about your{" "}
              <span className="text-[#2563EB]">Linux laptop hardware</span>.
            </h1>

            <p className="text-lg leading-relaxed text-[#64748B]">
              HardwareAI inspects your actual CPU, RAM topology, GPU, NVMe/SSD
              storage, motherboard, and BIOS using verified Linux utilities and
              answers in plain language via a local Ollama model — zero cloud
              APIs, zero fabricated specifications.
            </p>

            <div className="flex flex-wrap items-center gap-3">
              <Link
                href="/onboarding"
                className="inline-flex h-11 items-center gap-2 rounded-[12px] bg-[#2563EB] px-6 text-sm font-semibold text-white transition-colors hover:bg-[#1D4ED8]"
              >
                <span>Get Started</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/dashboard"
                className="inline-flex h-11 items-center gap-2 rounded-[12px] border border-[#E2E8F0] bg-[#FFFFFF] px-6 text-sm font-semibold text-[#0F172A] transition-colors hover:bg-[#F8FAFC]"
              >
                <span>Open Dashboard</span>
              </Link>
            </div>
          </div>

          {/* Product Architecture SVG Illustration */}
          <Card className="p-6">
            <div className="mb-3 flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[#64748B]">
                Local Execution Pipeline
              </span>
              <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                No Cloud Calls
              </span>
            </div>
            <svg
              viewBox="0 0 520 320"
              className="w-full h-auto"
              role="img"
              aria-label="HardwareAI local architecture diagram"
            >
              <rect x="10" y="12" width="500" height="52" rx="12" fill="#EFF6FF" stroke="#BFDBFE" />
              <text x="260" y="36" textAnchor="middle" fontSize="13" fontWeight="700" fill="#1E40AF">
                Next.js Local UI (127.0.0.1:3000)
              </text>
              <text x="260" y="53" textAnchor="middle" fontSize="11" fill="#3B82F6">
                Conversational AI • Live Hardware Cards • Diagnostics
              </text>

              <line x1="260" y1="64" x2="260" y2="86" stroke="#94A3B8" strokeWidth="2" />

              <rect x="10" y="86" width="500" height="56" rx="12" fill="#FFFFFF" stroke="#E2E8F0" />
              <text x="260" y="110" textAnchor="middle" fontSize="13" fontWeight="700" fill="#0F172A">
                FastAPI + AI Orchestrator + SQLite (127.0.0.1:8000)
              </text>
              <text x="260" y="128" textAnchor="middle" fontSize="11" fill="#64748B">
                Intent Detection • Allow-Listed Tool Registry • Anti-Hallucination Guard
              </text>

              <line x1="150" y1="142" x2="150" y2="170" stroke="#94A3B8" strokeWidth="2" />
              <line x1="370" y1="142" x2="370" y2="170" stroke="#94A3B8" strokeWidth="2" />

              <rect x="10" y="170" width="235" height="62" rx="12" fill="#F8FAFC" stroke="#CBD5E1" />
              <text x="127" y="196" textAnchor="middle" fontSize="12" fontWeight="700" fill="#0F172A">
                Local Ollama LLM
              </text>
              <text x="127" y="214" textAnchor="middle" fontSize="11" fill="#64748B">
                Qwen2.5 7B Instruct (127.0.0.1:11434)
              </text>

              <rect x="275" y="170" width="235" height="62" rx="12" fill="#F8FAFC" stroke="#CBD5E1" />
              <text x="392" y="196" textAnchor="middle" fontSize="12" fontWeight="700" fill="#0F172A">
                Secure Execution Engine
              </text>
              <text x="392" y="214" textAnchor="middle" fontSize="11" fill="#64748B">
                shell=False • Fixed Args • Timeouts
              </text>

              <line x1="392" y1="232" x2="392" y2="256" stroke="#94A3B8" strokeWidth="2" />

              <rect x="10" y="256" width="500" height="52" rx="12" fill="#ECFDF5" stroke="#A7F3D0" />
              <text x="260" y="279" textAnchor="middle" fontSize="12" fontWeight="700" fill="#065F46">
                Verified Linux Kernel &amp; Hardware Interfaces
              </text>
              <text x="260" y="296" textAnchor="middle" fontSize="11" fill="#047857">
                lscpu • lsblk -J • lspci • dmidecode • nvidia-smi • /proc • /sys/class/dmi
              </text>
            </svg>
          </Card>
        </section>

        {/* Features */}
        <section className="mt-16">
          <h2 className="text-2xl font-bold text-[#0F172A]">Core Capabilities</h2>
          <p className="mt-1 text-sm text-[#64748B]">
            Built with strict security boundaries and verifiable hardware provenance.
          </p>
          <div className="mt-6 grid gap-5 md:grid-cols-3">
            <Card>
              <CardContent className="space-y-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-[#2563EB]">
                  <Cpu className="h-5 w-5" />
                </div>
                <h3 className="font-semibold text-[#0F172A]">Verified System Inspection</h3>
                <p className="text-sm text-[#64748B]">
                  Reads structured outputs from lscpu, lsblk, lspci, dmidecode, /proc, and
                  /sys with per-field source and status tracking.
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="space-y-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-[#2563EB]">
                  <ShieldCheck className="h-5 w-5" />
                </div>
                <h3 className="font-semibold text-[#0F172A]">Zero Command Injection</h3>
                <p className="text-sm text-[#64748B]">
                  The LLM never executes shell commands. It can only request 10 fixed,
                  validated tools executed with shell=False and strict timeouts.
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="space-y-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-[#2563EB]">
                  <HardDrive className="h-5 w-5" />
                </div>
                <h3 className="font-semibold text-[#0F172A]">Accurate Upgrade Analysis</h3>
                <p className="text-sm text-[#64748B]">
                  Distinguishes free operating RAM from physical DIMM slots, soldered memory,
                  and firmware maximum capacity before recommending upgrades.
                </p>
              </CardContent>
            </Card>
          </div>
        </section>

        {/* How It Works */}
        <section className="mt-16">
          <h2 className="text-2xl font-bold text-[#0F172A]">How It Works</h2>
          <div className="mt-6 grid gap-5 md:grid-cols-4">
            {[
              {
                step: "01",
                title: "Connect Local Agent",
                desc: "Verify backend health, local Ollama model availability, and Linux utilities.",
              },
              {
                step: "02",
                title: "Scan Hardware",
                desc: "Run live inspection across CPU, RAM, GPU, storage, motherboard, and BIOS.",
              },
              {
                step: "03",
                title: "Ask Questions",
                desc: "Query upgradeability, specs, or missing permissions in natural language.",
              },
              {
                step: "04",
                title: "Inspect Evidence",
                desc: "Every AI answer links directly to verified facts, sources, and limitations.",
              },
            ].map((item) => (
              <Card key={item.step}>
                <CardContent className="space-y-2">
                  <span className="text-xs font-bold text-[#2563EB]">STEP {item.step}</span>
                  <h3 className="font-semibold text-[#0F172A]">{item.title}</h3>
                  <p className="text-sm text-[#64748B]">{item.desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* Privacy */}
        <section className="mt-16">
          <Card className="bg-[#FFFFFF]">
            <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-4">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
                  <Lock className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="font-semibold text-[#0F172A]">
                    Private &amp; Offline by Architecture
                  </h3>
                  <p className="mt-1 text-sm text-[#64748B]">
                    Hardware telemetry, chat history, and model inference stay 100% on your
                    machine (`127.0.0.1`). Disable Wi-Fi anytime and HardwareAI keeps working.
                  </p>
                </div>
              </div>
              <Link
                href="/onboarding"
                className="inline-flex shrink-0 items-center gap-2 rounded-[12px] border border-[#E2E8F0] px-4 py-2 text-sm font-medium text-[#0F172A] hover:bg-[#F8FAFC]"
              >
                <Terminal className="h-4 w-4 text-[#2563EB]" />
                <span>Start Setup</span>
              </Link>
            </CardContent>
          </Card>
        </section>
      </main>
    </div>
  );
}

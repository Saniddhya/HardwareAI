import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "@/services/format";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  children: ReactNode;
}

export function Button({
  variant = "primary",
  size = "md",
  className,
  children,
  ...props
}: ButtonProps) {
  const variantCls = {
    primary:
      "bg-[#2563EB] text-white hover:bg-[#1D4ED8] border border-transparent",
    secondary:
      "bg-[#0F172A] text-white hover:bg-[#1E293B] border border-transparent",
    outline:
      "bg-[#FFFFFF] text-[#0F172A] border border-[#E2E8F0] hover:bg-[#F8FAFC]",
    ghost: "bg-transparent text-[#0F172A] hover:bg-[#F1F5F9] border border-transparent",
    danger:
      "bg-red-600 text-white hover:bg-red-700 border border-transparent",
  }[variant];

  const sizeCls = {
    sm: "h-8 px-3 text-xs rounded-[10px]",
    md: "h-10 px-4 text-sm rounded-[12px]",
    lg: "h-11 px-6 text-base rounded-[12px]",
  }[size];

  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer",
        variantCls,
        sizeCls,
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}

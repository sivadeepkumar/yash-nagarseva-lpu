import { motion, type HTMLMotionProps } from "motion/react";
import { ArrowUpRight } from "lucide-react";
import type { ReactNode } from "react";

export const ease = [0.16, 1, 0.3, 1] as const;

export function Reveal({ delay = 0, y = 28, ...props }: HTMLMotionProps<"div"> & { delay?: number; y?: number }) {
  return (
    <motion.div
      initial={{ opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-12% 0px" }}
      transition={{ duration: 0.9, ease, delay }}
      {...props}
    />
  );
}

/** Editorial section header: breadcrumb, big outlined index number, title, accent rule. */
export function SectionHeader({ index, crumb, title, children }: { index: string; crumb: string; title: ReactNode; children?: ReactNode }) {
  return (
    <div className="relative">
      <div className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-[0.18em] text-fog">
        <span className="size-1.5 rounded-full bg-cobalt" />
        CivicAI <span className="text-haze">/</span> {crumb}
      </div>
      <div className="relative mt-6">
        <span aria-hidden className="outline-num pointer-events-none absolute -top-10 right-0 select-none font-semibold leading-none text-[110px] md:-top-16 md:text-[180px]">
          {index}
        </span>
        <Reveal>
          <h2 className="relative max-w-3xl text-balance text-4xl font-semibold leading-[1.05] tracking-[-0.03em] text-ink md:text-6xl">{title}</h2>
        </Reveal>
      </div>
      <div className="relative mt-8 h-px bg-mist">
        <motion.span
          className="absolute left-0 top-[-1px] h-[3px] w-40 rounded-full bg-cobalt"
          initial={{ scaleX: 0 }}
          whileInView={{ scaleX: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 1.1, ease }}
          style={{ originX: 0 }}
        />
      </div>
      {children && <Reveal delay={0.1} className="mt-6 max-w-2xl text-lg leading-relaxed text-slate">{children}</Reveal>}
    </div>
  );
}

export function Serif({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <span className={`font-serif font-normal italic tracking-[-0.01em] ${className}`}>{children}</span>;
}

export function PrimaryLink({ href, children, dark = false }: { href: string; children: ReactNode; dark?: boolean }) {
  return (
    <a
      href={href}
      className={`group relative inline-flex items-center gap-3 overflow-hidden rounded-full py-2 pl-6 pr-2 text-[15px] font-semibold transition-transform duration-300 active:scale-[0.98] ${
        dark ? "bg-white text-ink" : "bg-ink text-white"
      }`}
    >
      <span className="absolute inset-0 -translate-x-full bg-cobalt transition-transform duration-500 ease-out-expo group-hover:translate-x-0" />
      <span className="relative transition-colors group-hover:text-white">{children}</span>
      <span className={`relative grid size-9 place-items-center rounded-full transition-colors ${dark ? "bg-ink text-white" : "bg-white text-ink"} group-hover:bg-white group-hover:text-cobalt`}>
        <ArrowUpRight className="size-4 transition-transform duration-300 group-hover:rotate-45" />
      </span>
    </a>
  );
}

export function GhostLink({ href, children, dark = false }: { href: string; children: ReactNode; dark?: boolean }) {
  return (
    <a
      href={href}
      className={`inline-flex items-center gap-2 rounded-full border px-5 py-3 text-[15px] font-semibold transition-colors ${
        dark ? "border-white/25 text-white hover:bg-white/10" : "border-haze text-ink hover:border-ink hover:bg-white"
      }`}
    >
      {children}
    </a>
  );
}

export function StatusDot({ color, pulse = false }: { color: string; pulse?: boolean }) {
  return (
    <span className="relative inline-flex size-2.5">
      {pulse && <span className="absolute inset-0 rounded-full" style={{ background: color, animation: "ping-soft 1.8s ease-out infinite" }} />}
      <span className="relative size-2.5 rounded-full" style={{ background: color }} />
    </span>
  );
}

/** A clean iPhone-like frame; screens are built in HTML so they stay sharp and on-brand. */
export function Phone({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`relative aspect-[9/19.2] w-[280px] rounded-[46px] bg-ink p-[10px] shadow-[0_40px_80px_-30px_rgba(11,23,51,.45),0_0_0_1px_rgba(11,23,51,.08)] ${className}`}>
      <div className="relative h-full w-full overflow-hidden rounded-[37px] bg-chalk">
        <div className="absolute left-1/2 top-2.5 z-20 h-[26px] w-[92px] -translate-x-1/2 rounded-full bg-ink" />
        <div className="flex items-center justify-between px-7 pt-3.5 text-[11px] font-semibold text-ink">
          <span>9:41</span>
          <span className="flex items-center gap-1">
            <span className="h-2 w-3.5 rounded-[2px] border border-ink/70" />
          </span>
        </div>
        {children}
      </div>
    </div>
  );
}

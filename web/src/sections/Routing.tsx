import { useEffect, useState } from "react";
import { AnimatePresence, motion, useInView } from "motion/react";
import { useRef } from "react";
import { Brain, Check, CircleHelp, Copy, Gauge, ImageIcon, UserCheck } from "lucide-react";
import { Reveal, Serif, ease } from "../components/ui";
import { DEPARTMENTS } from "../lib/content";

type Example = {
  text: string;
  category: string;
  severity: string;
  confidence: number;
  dept: string; // department code, or TRIAGE
  note: string;
};

// Illustrative examples of the routing rule. Confidence below 0.70 always goes to a person.
const EXAMPLES: Example[] = [
  { text: "Garbage piling up near the bus stop for 4 days. Very bad smell.", category: "Garbage pile", severity: "Medium", confidence: 0.93, dept: "SANITATION", note: "Sent straight to the department" },
  { text: "Streetlight outside school gate not working since last week.", category: "Streetlight fault", severity: "High", confidence: 0.88, dept: "ELECTRICAL", note: "Sent straight to the department" },
  { text: "Something is wrong on the road near the temple, please check.", category: "Unclear", severity: "Medium", confidence: 0.41, dept: "TRIAGE", note: "Not sure, so an officer decides" },
];

export default function Routing() {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { margin: "-20% 0px" });
  const [i, setI] = useState(0);
  useEffect(() => {
    if (!inView) return;
    const id = setInterval(() => setI((v) => (v + 1) % EXAMPLES.length), 4200);
    return () => clearInterval(id);
  }, [inView]);
  const ex = EXAMPLES[i];
  const all = [...DEPARTMENTS, { code: "TRIAGE", name: "Triage Desk (a person reviews)" }];

  return (
    <section id="routing" className="relative overflow-hidden bg-ink py-28 text-white md:py-40">
      <div className="absolute inset-0 opacity-[0.5] [background-image:radial-gradient(rgba(255,255,255,.08)_1px,transparent_1px)] [background-size:22px_22px]" />
      <div className="absolute -top-40 left-1/2 size-[900px] -translate-x-1/2 rounded-full bg-[radial-gradient(circle,rgba(27,77,219,.35),transparent_60%)]" />

      <div className="relative mx-auto max-w-[1400px] px-5 md:px-10">
        <div className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-[0.18em] text-white/50">
          <span className="size-1.5 rounded-full bg-teal" /> CivicAI <span className="text-white/25">/</span> AI routing
        </div>
        <div className="mt-6 grid gap-8 md:grid-cols-[1.3fr_1fr] md:items-end">
          <Reveal>
            <h2 className="text-balance text-4xl font-semibold leading-[1.05] tracking-[-0.03em] md:text-6xl">
              AI suggests. Rules decide. <Serif className="text-[#7FE3CF]">People confirm.</Serif>
            </h2>
          </Reveal>
          <Reveal delay={0.1}>
            <p className="text-lg leading-relaxed text-white/65">
              The AI never rejects a complaint. When it isn't sure, or the photo doesn't match the words, the complaint goes to
              a trained officer instead of a guess.
            </p>
          </Reveal>
        </div>

        <div ref={ref} className="mt-16 grid items-stretch gap-4 lg:grid-cols-[1fr_auto_1fr_auto_1fr]">
          {/* input */}
          <Panel label="Complaint" icon={<ImageIcon className="size-4" />}>
            <AnimatePresence mode="wait">
              <motion.p
                key={i}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.45, ease }}
                className="text-xl font-medium leading-snug text-white"
              >
                "{ex.text}"
              </motion.p>
            </AnimatePresence>
            <div className="mt-6 flex gap-2 text-[12px] text-white/55">
              <span className="rounded-full border border-white/15 px-3 py-1">1 photo</span>
              <span className="rounded-full border border-white/15 px-3 py-1">GPS pin</span>
            </div>
          </Panel>

          <Connector />

          {/* analysis */}
          <Panel label="AI analysis" icon={<Brain className="size-4" />} accent>
            <AnimatePresence mode="wait">
              <motion.ul key={i} className="space-y-2.5 text-[14px]">
                {[
                  { k: "Problem", v: ex.category, icon: <Check className="size-3.5" /> },
                  { k: "Severity", v: ex.severity, icon: <Gauge className="size-3.5" /> },
                  { k: "Confidence", v: ex.confidence.toFixed(2), icon: <Brain className="size-3.5" />, bar: ex.confidence },
                  { k: "Same problem within 100 m?", v: "Checked", icon: <Copy className="size-3.5" /> },
                ].map((r, n) => (
                  <motion.li
                    key={r.k}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.4, ease, delay: 0.25 + n * 0.12 }}
                    className="rounded-xl bg-white/[0.06] px-3.5 py-2.5"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <span className="flex items-center gap-2 text-white/55">
                        {r.icon}
                        {r.k}
                      </span>
                      <b className="font-semibold text-white">{r.v}</b>
                    </div>
                    {r.bar !== undefined && (
                      <div className="relative mt-2 h-1.5 rounded-full bg-white/10">
                        <motion.div
                          className="h-full rounded-full"
                          style={{ background: r.bar >= 0.7 ? "#0E9F87" : "#F2683A" }}
                          initial={{ width: 0 }}
                          animate={{ width: `${r.bar * 100}%` }}
                          transition={{ duration: 0.9, ease, delay: 0.4 }}
                        />
                        <span className="absolute -top-1 bottom-[-4px] left-[70%] w-px bg-white/50" title="0.70 threshold" />
                      </div>
                    )}
                  </motion.li>
                ))}
              </motion.ul>
            </AnimatePresence>
          </Panel>

          <Connector />

          {/* output */}
          <Panel label="Exactly one owner" icon={<UserCheck className="size-4" />}>
            <ul className="space-y-1.5">
              {all.map((d) => {
                const on = d.code === ex.dept;
                return (
                  <li
                    key={d.code}
                    className={`flex items-center justify-between rounded-xl px-3.5 py-2.5 text-[14px] transition-all duration-500 ${
                      on ? (d.code === "TRIAGE" ? "bg-ember text-white" : "bg-teal text-white") : "text-white/45"
                    }`}
                  >
                    <span className="flex items-center gap-2">
                      {d.code === "TRIAGE" && <CircleHelp className="size-3.5" />}
                      {d.name}
                    </span>
                    {on && <Check className="size-4" />}
                  </li>
                );
              })}
            </ul>
            <AnimatePresence mode="wait">
              <motion.p
                key={i}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ delay: 0.8 }}
                className="mt-4 text-[13px] text-white/55"
              >
                {ex.note}
              </motion.p>
            </AnimatePresence>
          </Panel>
        </div>

        <div className="mt-6 flex justify-center gap-2" role="tablist" aria-label="Examples">
          {EXAMPLES.map((e, n) => (
            <button
              key={n}
              role="tab"
              aria-selected={n === i}
              aria-label={`Example ${n + 1}: ${e.category}`}
              onClick={() => setI(n)}
              className={`h-1.5 rounded-full transition-all ${n === i ? "w-8 bg-white" : "w-3 bg-white/25"}`}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

function Panel({ label, icon, children, accent = false }: { label: string; icon: React.ReactNode; children: React.ReactNode; accent?: boolean }) {
  return (
    <div
      className={`relative rounded-[28px] border p-6 backdrop-blur ${
        accent ? "border-teal/40 bg-gradient-to-b from-teal/15 to-white/[0.03]" : "border-white/10 bg-white/[0.04]"
      }`}
    >
      <div className="mb-5 flex items-center gap-2 text-[12px] font-semibold uppercase tracking-[0.14em] text-white/50">
        {icon}
        {label}
      </div>
      {children}
    </div>
  );
}

function Connector() {
  return (
    <div className="flex items-center justify-center py-1 lg:py-0" aria-hidden>
      <svg className="hidden h-6 w-16 lg:block" viewBox="0 0 64 24" preserveAspectRatio="none">
        <path d="M0 12 H64" stroke="#4DA8F0" strokeWidth="2" strokeDasharray="6 6" style={{ animation: "flow 1.2s linear infinite" }} />
      </svg>
      <svg className="h-10 w-6 lg:hidden" viewBox="0 0 24 40">
        <path d="M12 0 V40" stroke="#4DA8F0" strokeWidth="2" strokeDasharray="6 6" style={{ animation: "flow 1.2s linear infinite" }} />
      </svg>
    </div>
  );
}

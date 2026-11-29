import { motion, useMotionTemplate, useMotionValue, useSpring, useTransform } from "motion/react";
import { ArrowLeftRight, BellRing, ClipboardList, Eye, FileClock, Fingerprint, Languages, LockKeyhole, Timer, Users, WifiOff } from "lucide-react";
import { GhostLink, PrimaryLink, Reveal, SectionHeader, Serif, StatusDot, ease } from "../components/ui";
import { CATEGORIES, LINKS } from "../lib/content";
import { Wordmark } from "./Nav";

export function Marquee() {
  const row = [...CATEGORIES, ...CATEGORIES];
  return (
    <section aria-label="Problems you can report" className="relative overflow-hidden border-y border-mist bg-chalk py-6">
      <div className="flex w-max animate-[marquee_48s_linear_infinite] gap-3 hover:[animation-play-state:paused]">
        {row.map((c, i) => (
          <span key={i} className="flex items-center gap-3 whitespace-nowrap text-2xl font-medium tracking-[-0.02em] text-slate md:text-3xl">
            {c}
            <span className="text-cobalt">✦</span>
          </span>
        ))}
      </div>
      <div className="pointer-events-none absolute inset-y-0 left-0 w-24 bg-gradient-to-r from-chalk" />
      <div className="pointer-events-none absolute inset-y-0 right-0 w-24 bg-gradient-to-l from-chalk" />
    </section>
  );
}

const TRUST = [
  {
    icon: Fingerprint,
    title: "Your Aadhaar is never stored",
    body: "Sign in with Google, or with your mobile number and Aadhaar. Aadhaar is used once to confirm you're a real person; staff only ever see “Verified ✓”, never the number.",
    span: "md:col-span-2",
    visual: (
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <span className="rounded-xl border border-mist bg-paper px-4 py-2.5 font-mono text-[15px] tracking-[0.2em] text-fog">•••• •••• ••••</span>
        <span className="text-fog">→</span>
        <span className="rounded-full bg-leaf-soft px-4 py-2 text-[14px] font-semibold text-[#3D7F22]">Verified ✓</span>
      </div>
    ),
  },
  { icon: LockKeyhole, title: "Photos stay private", body: "Only you and the department that owns the problem can open your photos. Hidden location data is removed." },
  { icon: Users, title: "Neighbours count", body: "Same problem within 100 m? Reports are joined into one, and more reporters raise its priority." },
  { icon: FileClock, title: "Every step on record", body: "Each change is logged with who did it and when. Nothing quietly disappears." },
  { icon: Eye, title: "Exactly one owner", body: "Only the responsible department is alerted, so a complaint is never lost between offices." },
];

export function Trust() {
  return (
    <section id="trust" className="mx-auto max-w-[1400px] px-5 py-28 md:px-10 md:py-40">
      <SectionHeader index="02" crumb="Privacy & trust" title={<>Built like a public service <Serif className="text-teal">should be</Serif>.</>}>
        Clear rules, written into the system rather than left to good intentions.
      </SectionHeader>
      <div className="mt-14 grid gap-4 md:grid-cols-3">
        {TRUST.map((t, i) => (
          <Reveal key={t.title} delay={i * 0.06} className={`group relative overflow-hidden rounded-[28px] border border-mist bg-chalk p-7 transition-shadow duration-500 hover:shadow-[0_30px_60px_-35px_rgba(11,23,51,.35)] ${t.span ?? ""}`}>
            <div className="grid size-11 place-items-center rounded-2xl bg-cobalt-soft text-cobalt transition-colors duration-500 group-hover:bg-cobalt group-hover:text-white">
              <t.icon className="size-5" />
            </div>
            <h3 className="mt-6 text-xl font-semibold tracking-[-0.02em] text-ink">{t.title}</h3>
            <p className="mt-2 leading-relaxed text-slate">{t.body}</p>
            {t.visual}
          </Reveal>
        ))}
      </div>
    </section>
  );
}

const SAMPLE_ROWS = [
  { id: "GRV-2026-11-000131", what: "Blocked drain", sev: "High", status: "New", dot: "#F2683A", sla: "46h left" },
  { id: "GRV-2026-11-000127", what: "Sewage overflow", sev: "Critical", status: "In progress", dot: "#1B4DDB", sla: "9h left" },
  { id: "GRV-2026-11-000119", what: "Waterlogging", sev: "Medium", status: "Assigned", dot: "#1B4DDB", sla: "2 days left" },
  { id: "GRV-2026-11-000102", what: "Blocked drain", sev: "Low", status: "Fixed", dot: "#5DB33A", sla: "On time" },
];

const FEATURES = [
  { icon: ClipboardList, t: "One inbox per department", s: "New, assigned, in progress and overdue, in tabs." },
  { icon: Timer, t: "Deadlines that show", s: "Critical 24 h · High 48 h · Medium 72 h · Low 7 days." },
  { icon: ArrowLeftRight, t: "Transfers with a reason", s: "Wrong desk? Request a transfer; triage approves it." },
  { icon: BellRing, t: "Central view for officials", s: "Every department, on time vs overdue, on one map." },
];

export function Departments() {
  return (
    <section id="departments" className="relative overflow-hidden border-t border-mist bg-chalk py-28 md:py-40">
      <div className="mx-auto max-w-[1400px] px-5 md:px-10">
        <SectionHeader index="03" crumb="For departments" title={<>A calm desk for the people <Serif className="text-cobalt">who fix things</Serif>.</>}>
          Department admins review and assign, field workers resolve from their phone, and senior officials see the whole city.
        </SectionHeader>

        <div className="mt-16 grid gap-10 lg:grid-cols-[1.5fr_1fr] lg:items-center">
          <Reveal className="relative">
            <div className="absolute -inset-6 rounded-[40px] bg-[radial-gradient(ellipse_at_top_left,rgba(27,77,219,.12),transparent_60%)]" />
            <div className="relative overflow-hidden rounded-[24px] border border-mist bg-white shadow-[0_50px_100px_-50px_rgba(11,23,51,.45)]">
              <div className="flex items-center justify-between border-b border-mist bg-paper px-5 py-3">
                <div className="flex gap-1.5">
                  <span className="size-2.5 rounded-full bg-haze" />
                  <span className="size-2.5 rounded-full bg-haze" />
                  <span className="size-2.5 rounded-full bg-haze" />
                </div>
                <span className="text-[12px] font-medium text-fog">Drainage & Sewerage · Department desk</span>
                <span className="rounded-full bg-mist px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-fog">Example</span>
              </div>
              <div className="grid grid-cols-2 gap-3 p-5 sm:grid-cols-4">
                {[
                  { k: "New", v: "12", c: "#F2683A" },
                  { k: "Overdue", v: "3", c: "#C2412A" },
                  { k: "In progress", v: "18", c: "#1B4DDB" },
                  { k: "Fixed this week", v: "41", c: "#5DB33A" },
                ].map((k, n) => (
                  <motion.div
                    key={k.k}
                    initial={{ opacity: 0, y: 10 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true }}
                    transition={{ duration: 0.6, ease, delay: 0.2 + n * 0.08 }}
                    className="rounded-2xl border border-mist p-3.5"
                  >
                    <div className="flex items-center gap-2 text-[12px] text-fog">
                      <span className="size-2 rounded-full" style={{ background: k.c }} />
                      {k.k}
                    </div>
                    <div className="mt-1 text-3xl font-semibold tabular-nums tracking-tight text-ink">{k.v}</div>
                  </motion.div>
                ))}
              </div>
              <div className="overflow-x-auto px-5 pb-5">
                <table className="w-full min-w-[520px] text-left text-[13px]">
                  <thead className="text-[11px] uppercase tracking-wider text-fog">
                    <tr>
                      <th className="pb-2 font-medium">Complaint</th>
                      <th className="pb-2 font-medium">Problem</th>
                      <th className="pb-2 font-medium">Severity</th>
                      <th className="pb-2 font-medium">Status</th>
                      <th className="pb-2 font-medium">Deadline</th>
                    </tr>
                  </thead>
                  <tbody>
                    {SAMPLE_ROWS.map((r, n) => (
                      <motion.tr
                        key={r.id}
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        viewport={{ once: true }}
                        transition={{ delay: 0.5 + n * 0.08 }}
                        className={`border-t border-mist ${n === 1 ? "bg-cobalt-soft/50" : ""}`}
                      >
                        <td className="py-2.5 font-mono text-[11.5px] text-slate">{r.id}</td>
                        <td className="py-2.5 font-medium text-ink">{r.what}</td>
                        <td className="py-2.5 text-slate">{r.sev}</td>
                        <td className="py-2.5">
                          <span className="inline-flex items-center gap-1.5 text-ink">
                            <StatusDot color={r.dot} />
                            {r.status}
                          </span>
                        </td>
                        <td className={`py-2.5 ${r.sla.startsWith("9h") ? "font-semibold text-[#C2412A]" : "text-slate"}`}>{r.sla}</td>
                      </motion.tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </Reveal>

          <ul className="space-y-2">
            {FEATURES.map((f, i) => (
              <Reveal key={f.t} delay={i * 0.08}>
                <li className="flex gap-4 rounded-2xl p-4 transition-colors hover:bg-paper">
                  <f.icon className="mt-0.5 size-5 shrink-0 text-cobalt" />
                  <div>
                    <b className="block text-[17px] font-semibold text-ink">{f.t}</b>
                    <span className="text-slate">{f.s}</span>
                  </div>
                </li>
              </Reveal>
            ))}
            <Reveal delay={0.4} className="pt-4 pl-4">
              <GhostLink href={LINKS.staff}>Staff login →</GhostLink>
            </Reveal>
          </ul>
        </div>
      </div>
    </section>
  );
}

export function MobileApp() {
  return (
    <section className="mx-auto max-w-[1400px] px-5 py-28 md:px-10 md:py-40">
      <SectionHeader index="04" crumb="Mobile app" title={<>In your pocket, <Serif className="text-teal">in your language</Serif>.</>} />
      <div className="mt-14 grid gap-4 md:grid-cols-3">
        <Reveal className="rounded-[28px] bg-ink p-8 text-white md:col-span-2">
          <Languages className="size-6 text-[#7FE3CF]" />
          <div className="mt-8 flex flex-wrap items-baseline gap-x-8 gap-y-2 text-5xl font-semibold tracking-[-0.03em] md:text-7xl">
            <span>English</span>
            <span className="text-white/70">हिन्दी</span>
            <span className="dawn-text">తెలుగు</span>
          </div>
          <p className="mt-8 max-w-lg text-white/65">The CivicAI app speaks three languages. Report a problem, follow it and reopen it from your phone, the same as on the web.</p>
        </Reveal>
        <Reveal delay={0.1} className="rounded-[28px] border border-mist bg-chalk p-8">
          <WifiOff className="size-6 text-cobalt" />
          <h3 className="mt-8 text-2xl font-semibold tracking-[-0.02em] text-ink">Works where signal doesn't</h3>
          <p className="mt-3 leading-relaxed text-slate">Field workers can start and finish jobs offline. The app sends them as soon as the phone is back online, and checks nothing changed first.</p>
        </Reveal>
      </div>
    </section>
  );
}

export function FinalCta() {
  // gentle 3D tilt that follows the pointer
  const mx = useMotionValue(0);
  const my = useMotionValue(0);
  const rx = useSpring(useTransform(my, [-0.5, 0.5], [9, -9]), { stiffness: 120, damping: 16 });
  const ry = useSpring(useTransform(mx, [-0.5, 0.5], [-11, 11]), { stiffness: 120, damping: 16 });
  const glareX = useTransform(mx, [-0.5, 0.5], ["20%", "80%"]);
  const glareY = useTransform(my, [-0.5, 0.5], ["10%", "70%"]);
  const glare = useMotionTemplate`radial-gradient(circle at ${glareX} ${glareY}, rgba(255,255,255,.75), transparent 55%)`;

  const onMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    mx.set((e.clientX - r.left) / r.width - 0.5);
    my.set((e.clientY - r.top) / r.height - 0.5);
  };
  const onLeave = () => {
    mx.set(0);
    my.set(0);
  };

  const chips = [
    { label: "Reported", color: "#F2683A", cls: "left-[-2%] top-[18%]", d: 0 },
    { label: "In progress", color: "#1B4DDB", cls: "right-[-4%] top-[42%]", d: 0.8 },
    { label: "Resolved", color: "#5DB33A", cls: "bottom-[12%] left-[6%]", d: 1.6 },
  ];

  return (
    <section className="px-3 pb-3 md:px-6 md:pb-6">
      <div className="relative overflow-hidden rounded-[36px] border border-mist bg-chalk px-6 py-20 md:px-16 md:py-24">
        {/* aurora */}
        <div className="absolute -left-[10%] -top-[30%] size-[70%] rounded-full bg-[radial-gradient(circle,rgba(27,77,219,.20),transparent_62%)] blur-2xl" />
        <div className="absolute -bottom-[35%] right-[-5%] size-[70%] rounded-full bg-[radial-gradient(circle,rgba(14,159,135,.20),transparent_60%)] blur-2xl" />
        <div className="absolute right-[25%] top-[10%] size-[35%] rounded-full bg-[radial-gradient(circle,rgba(93,179,58,.14),transparent_60%)] blur-2xl" />
        <div className="hairline-grid absolute inset-0 [mask-image:radial-gradient(ellipse_60%_70%_at_75%_50%,black,transparent)]" />
        <div className="grain absolute inset-0 opacity-40" />

        <div className="relative grid items-center gap-14 md:grid-cols-[1.1fr_1fr]">
          <div className="max-w-2xl">
            <p className="flex items-center gap-2 text-[12px] font-semibold uppercase tracking-[0.2em] text-cobalt">
              <span className="size-1.5 rounded-full bg-cobalt" /> Report · Track · Resolve
            </p>
            <h2 className="mt-6 text-balance text-5xl font-semibold leading-[0.98] tracking-[-0.04em] text-ink md:text-7xl">
              Seen something broken? <Serif className="dawn-text pr-1">Tell the city.</Serif>
            </h2>
            <p className="mt-6 max-w-md text-lg leading-relaxed text-slate">It takes a minute. Sign in once with Google or your mobile number. After that, just report.</p>
            <div className="mt-10 flex flex-wrap gap-3">
              <PrimaryLink href={LINKS.report}>Report a problem</PrimaryLink>
              <GhostLink href={LINKS.track}>Track my complaint</GhostLink>
            </div>
          </div>

          <div className="relative mx-auto aspect-square w-full max-w-[460px] [perspective:1200px]" onPointerMove={onMove} onPointerLeave={onLeave}>
            {/* slow colour halo behind the glass */}
            <div
              aria-hidden
              className="absolute inset-[3%] rounded-full opacity-60 blur-3xl"
              style={{ background: "conic-gradient(from 0deg, #1B4DDB, #4DA8F0, #0E9F87, #5DB33A, #1B4DDB)", animation: "orbit 22s linear infinite" }}
            />
            <motion.div
              style={{ rotateX: rx, rotateY: ry, transformStyle: "preserve-3d" }}
              initial={{ opacity: 0, y: 40, scale: 0.94 }}
              whileInView={{ opacity: 1, y: 0, scale: 1 }}
              viewport={{ once: true }}
              transition={{ duration: 1.2, ease }}
              className="absolute inset-[9%] grid place-items-center rounded-[48px] border border-white/90 bg-white/50 shadow-[0_50px_90px_-45px_rgba(11,23,51,.55),inset_0_1px_0_rgba(255,255,255,1),inset_0_-30px_60px_-40px_rgba(27,77,219,.25)] backdrop-blur-2xl"
            >
              <motion.div aria-hidden className="pointer-events-none absolute inset-0 rounded-[48px]" style={{ background: glare }} />
              <div aria-hidden className="pointer-events-none absolute inset-x-6 top-3 h-1/3 rounded-t-[40px] bg-gradient-to-b from-white/80 to-transparent" />
              <img
                src="/landing/brand/civicai-mark-hd.webp"
                alt="CivicAI logo"
                width={991}
                height={1200}
                loading="lazy"
                decoding="async"
                className="relative w-[62%] select-none [transform:translateZ(60px)]"
                draggable={false}
              />
            </motion.div>

            {chips.map((c) => (
              <motion.span
                key={c.label}
                aria-hidden
                className={`absolute ${c.cls} flex items-center gap-2 rounded-full border border-white/90 bg-white/70 px-3.5 py-2 text-[13px] font-semibold text-ink shadow-[0_12px_30px_-14px_rgba(11,23,51,.4)] backdrop-blur-xl`}
                animate={{ y: [0, -8, 0] }}
                transition={{ duration: 4.5, repeat: Infinity, ease: "easeInOut", delay: c.d }}
              >
                <span className="size-2.5 rounded-full" style={{ background: c.color }} />
                {c.label}
              </motion.span>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="mx-auto max-w-[1400px] px-5 pb-10 pt-16 md:px-10">
      <div className="flex flex-col justify-between gap-10 md:flex-row">
        <div>
          <Wordmark />
          <p className="mt-4 max-w-xs font-serif text-xl italic text-slate">A smarter, cleaner, better city.</p>
        </div>
        <div className="grid grid-cols-2 gap-10 text-[14px] sm:grid-cols-3">
          <div>
            <h4 className="mb-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-fog">Citizens</h4>
            <ul className="space-y-2 text-slate">
              <li><a className="hover:text-ink" href={LINKS.report}>Report a problem</a></li>
              <li><a className="hover:text-ink" href={LINKS.track}>Track my complaint</a></li>
              <li><a className="hover:text-ink" href="#trust">Privacy</a></li>
            </ul>
          </div>
          <div>
            <h4 className="mb-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-fog">Staff</h4>
            <ul className="space-y-2 text-slate">
              <li><a className="hover:text-ink" href={LINKS.staff}>Staff login</a></li>
              <li><a className="hover:text-ink" href="#departments">For departments</a></li>
            </ul>
          </div>
          <div>
            <h4 className="mb-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-fog">About</h4>
            <ul className="space-y-2 text-slate">
              <li><a className="hover:text-ink" href="#how">How it works</a></li>
              <li><a className="hover:text-ink" href="#routing">AI routing</a></li>
            </ul>
          </div>
        </div>
      </div>
      <div className="mt-14 flex flex-col justify-between gap-2 border-t border-mist pt-6 text-[13px] text-fog sm:flex-row">
        <span>CivicAI by NagarSeva · Digital governance</span>
        <span>Demo build: OTP is shown on screen; Aadhaar is checked for format only.</span>
      </div>
    </footer>
  );
}

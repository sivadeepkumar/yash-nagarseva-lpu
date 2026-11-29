import { Check, ChevronLeft, MapPin, Mic, RotateCcw, Sparkles } from "lucide-react";

/** Little illustrated "photos" so the mockups never depend on stock images. */
export function StreetPhoto({ clean = false, className = "" }: { clean?: boolean; className?: string }) {
  return (
    <svg viewBox="0 0 200 140" className={className} role="img" aria-label={clean ? "Street after cleaning" : "Garbage pile at a bus stop"}>
      <defs>
        <linearGradient id={`sky${clean}`} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor={clean ? "#BFE0FA" : "#D9DFE6"} />
          <stop offset="1" stopColor={clean ? "#EAF5FD" : "#EEF0F2"} />
        </linearGradient>
      </defs>
      <rect width="200" height="140" fill={`url(#sky${clean})`} />
      <rect x="12" y="30" width="38" height="70" fill="#C9D3E3" />
      <rect x="140" y="18" width="46" height="82" fill="#B7C5DC" />
      <rect x="148" y="28" width="8" height="8" fill="#EAF0F8" />
      <rect x="164" y="28" width="8" height="8" fill="#EAF0F8" />
      <rect x="148" y="44" width="8" height="8" fill="#EAF0F8" />
      <rect x="0" y="98" width="200" height="42" fill="#D4D9DC" />
      <rect x="0" y="96" width="200" height="4" fill="#BFC6CB" />
      {/* bus stop */}
      <rect x="64" y="52" width="58" height="5" rx="2" fill="#1B4DDB" />
      <rect x="66" y="57" width="3" height="41" fill="#7C8AA3" />
      <rect x="117" y="57" width="3" height="41" fill="#7C8AA3" />
      <rect x="72" y="80" width="40" height="4" rx="2" fill="#9AA6BA" />
      {clean ? (
        <>
          <rect x="128" y="76" width="14" height="22" rx="2" fill="#0E9F87" />
          <rect x="126" y="73" width="18" height="4" rx="2" fill="#0B6E5E" />
          <circle cx="40" cy="88" r="9" fill="#6FBF4A" />
          <rect x="39" y="90" width="2" height="8" fill="#5A6A52" />
        </>
      ) : (
        <>
          <ellipse cx="100" cy="102" rx="44" ry="12" fill="#8E7F66" />
          <circle cx="78" cy="96" r="9" fill="#5E6E5A" />
          <circle cx="96" cy="92" r="11" fill="#2C2F36" />
          <circle cx="114" cy="96" r="9" fill="#A2876A" />
          <rect x="120" y="88" width="14" height="10" rx="2" transform="rotate(18 127 93)" fill="#E9E2D3" />
          <circle cx="88" cy="101" r="6" fill="#C6B9A2" />
          <rect x="128" y="76" width="14" height="22" rx="2" transform="rotate(-24 135 87)" fill="#5E6B78" />
        </>
      )}
    </svg>
  );
}

function AppBar({ title }: { title: string }) {
  return (
    <div className="flex items-center gap-2 px-5 pb-3 pt-4">
      <ChevronLeft className="size-4 text-fog" />
      <span className="text-[14px] font-semibold text-ink">{title}</span>
    </div>
  );
}

export function ReportScreen() {
  return (
    <div className="flex h-full flex-col text-[11px]">
      <AppBar title="Report a problem" />
      <div className="flex-1 space-y-2.5 px-4">
        <div className="rounded-2xl border border-mist bg-white p-3">
          <div className="mb-1.5 flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-fog">
            1 · What's wrong <Mic className="size-3.5 text-cobalt" />
          </div>
          <p className="leading-snug text-ink">Garbage has been piling up near the bus stop for 4 days. Very bad smell.</p>
        </div>
        <div className="rounded-2xl border border-mist bg-white p-3">
          <div className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-fog">2 · Photo</div>
          <div className="flex gap-2">
            <StreetPhoto className="h-16 w-20 rounded-lg" />
            <div className="grid h-16 w-16 place-items-center rounded-lg border border-dashed border-haze text-lg text-fog">+</div>
          </div>
        </div>
        <div className="overflow-hidden rounded-2xl border border-mist bg-white">
          <div className="px-3 pt-3 text-[10px] font-semibold uppercase tracking-wider text-fog">3 · Where</div>
          <div className="hairline-grid relative mt-2 h-24 bg-cobalt-soft/60">
            <div className="absolute inset-x-0 top-1/2 h-3 -translate-y-1/2 bg-white/80" />
            <div className="absolute inset-y-0 left-[38%] w-3 bg-white/80" />
            <MapPin className="absolute left-[42%] top-[22%] size-7 fill-ember text-white drop-shadow" />
          </div>
        </div>
      </div>
      <div className="p-4">
        <div className="rounded-full bg-ink py-3 text-center text-[12px] font-semibold text-white">Submit complaint</div>
      </div>
    </div>
  );
}

export function TrackScreen() {
  const steps = [
    { t: "Registered", s: "Sent to Sanitation", done: true },
    { t: "Being checked", s: "Department confirmed it", done: true },
    { t: "Worker assigned", s: "Field team on the way", done: true, now: true },
    { t: "Fixed", s: "You'll see an after photo", done: false },
  ];
  return (
    <div className="flex h-full flex-col text-[11px]">
      <AppBar title="My complaint" />
      <div className="space-y-2.5 px-4">
        <div className="rounded-2xl bg-ink p-3.5 text-white">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] text-white/60">GRV-2026-11-000128</span>
            <span className="inline-flex items-center gap-1 rounded-full bg-teal/25 px-2 py-0.5 text-[9px] font-semibold text-[#7FE3CF]">
              <Sparkles className="size-2.5" /> AI routed
            </span>
          </div>
          <div className="mt-2 text-[15px] font-semibold">Garbage pile</div>
          <div className="mt-3 grid grid-cols-2 gap-2 text-[10px]">
            <div className="rounded-lg bg-white/10 p-2">
              <div className="text-white/55">Department</div>
              <div className="font-semibold">Sanitation</div>
            </div>
            <div className="rounded-lg bg-white/10 p-2">
              <div className="text-white/55">Severity</div>
              <div className="font-semibold text-[#FFB89A]">Medium</div>
            </div>
          </div>
        </div>
        <div className="rounded-2xl border border-mist bg-white p-3.5">
          <ol className="relative space-y-3 border-l border-mist pl-4">
            {steps.map((s) => (
              <li key={s.t} className="relative">
                <span
                  className={`absolute -left-[21.5px] top-0.5 grid size-3 place-items-center rounded-full ring-4 ring-white ${
                    s.now ? "bg-cobalt" : s.done ? "bg-leaf" : "bg-haze"
                  }`}
                />
                <div className={`font-semibold ${s.done ? "text-ink" : "text-fog"}`}>{s.t}</div>
                <div className="text-[10px] text-fog">{s.s}</div>
              </li>
            ))}
          </ol>
        </div>
        <div className="rounded-xl bg-cobalt-soft px-3 py-2 text-[10px] text-cobalt-deep">2 people nearby reported the same problem. Linked to this one.</div>
      </div>
    </div>
  );
}

export function ResolveScreen() {
  return (
    <div className="flex h-full flex-col text-[11px]">
      <AppBar title="Fixed" />
      <div className="space-y-2.5 px-4">
        <div className="grid grid-cols-2 gap-2">
          <figure>
            <StreetPhoto className="aspect-[4/3] w-full rounded-xl" />
            <figcaption className="mt-1 text-[9px] font-semibold uppercase tracking-wider text-fog">Before</figcaption>
          </figure>
          <figure>
            <StreetPhoto clean className="aspect-[4/3] w-full rounded-xl ring-2 ring-leaf" />
            <figcaption className="mt-1 text-[9px] font-semibold uppercase tracking-wider text-leaf">After</figcaption>
          </figure>
        </div>
        <div className="rounded-2xl border border-mist bg-white p-3.5">
          <span className="inline-flex items-center gap-1 rounded-full bg-leaf-soft px-2 py-0.5 text-[10px] font-semibold text-[#3D7F22]">
            <Check className="size-3" /> Fixed
          </span>
          <p className="mt-2 leading-snug text-ink">"Area cleared and a new bin placed at the stop."</p>
          <p className="mt-1 text-[10px] text-fog">Sanitation & Solid Waste</p>
        </div>
        <div className="rounded-2xl border border-mist bg-white p-3.5">
          <p className="text-ink">Not fixed properly?</p>
          <div className="mt-2 inline-flex items-center gap-1.5 rounded-full border border-haze px-3 py-1.5 text-[10px] font-semibold text-ink">
            <RotateCcw className="size-3" /> Reopen within 7 days
          </div>
        </div>
      </div>
    </div>
  );
}

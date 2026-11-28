import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Menu, X } from "lucide-react";
import { LINKS } from "../lib/content";

const items = [
  { href: "#how", label: "How it works" },
  { href: "#routing", label: "AI routing" },
  { href: "#trust", label: "Privacy" },
  { href: "#departments", label: "For departments" },
];

export function Wordmark({ light = false }: { light?: boolean }) {
  return (
    <a href="#top" className="flex items-center gap-2.5" aria-label="CivicAI by NagarSeva, home">
      <img src="/landing/brand/civicai-mark.webp" alt="" width={30} height={36} className="h-9 w-auto" />
      <span className="leading-none">
        <span className={`block text-[19px] font-bold tracking-[-0.03em] ${light ? "text-white" : "text-ink"}`}>
          Civic<span className="dawn-text">AI</span>
        </span>
        <span className={`block text-[10px] font-medium tracking-[0.08em] ${light ? "text-white/60" : "text-fog"}`}>by NagarSeva</span>
      </span>
    </a>
  );
}

export default function Nav() {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 24);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);

  return (
    <header className="fixed inset-x-0 top-0 z-50 px-3 pt-3 md:px-6">
      <nav
        className={`mx-auto flex max-w-[1400px] items-center justify-between rounded-full px-3 py-2 transition-all duration-500 md:px-4 ${
          scrolled ? "border border-mist bg-chalk/80 shadow-[0_10px_30px_-18px_rgba(11,23,51,.35)] backdrop-blur-xl" : "border border-transparent"
        }`}
      >
        <Wordmark />
        <ul className="hidden items-center gap-1 lg:flex">
          {items.map((i) => (
            <li key={i.href}>
              <a href={i.href} className="rounded-full px-4 py-2 text-[14px] font-medium text-slate transition-colors hover:bg-white hover:text-ink">
                {i.label}
              </a>
            </li>
          ))}
        </ul>
        <div className="flex items-center gap-2">
          <a href={LINKS.staff} className="hidden rounded-full px-4 py-2 text-[14px] font-medium text-slate hover:text-ink sm:block">
            Staff login
          </a>
          <a href={LINKS.report} className="whitespace-nowrap rounded-full bg-ink px-4 py-2.5 text-[14px] font-semibold text-white transition-colors hover:bg-cobalt sm:px-5">
            Report<span className="hidden sm:inline"> a problem</span>
          </a>
          <button
            className="grid size-10 place-items-center rounded-full text-ink lg:hidden"
            onClick={() => setOpen((v) => !v)}
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
          >
            {open ? <X className="size-5" /> : <Menu className="size-5" />}
          </button>
        </div>
      </nav>
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            className="mx-auto mt-2 max-w-[1400px] rounded-3xl border border-mist bg-chalk/95 p-3 shadow-xl backdrop-blur-xl lg:hidden"
          >
            {[...items, { href: LINKS.track, label: "Track my complaint" }, { href: LINKS.staff, label: "Staff login" }].map((i) => (
              <a key={i.href} href={i.href} onClick={() => setOpen(false)} className="block rounded-2xl px-4 py-3 text-[16px] font-medium text-ink hover:bg-white">
                {i.label}
              </a>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}

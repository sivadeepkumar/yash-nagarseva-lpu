import { useEffect } from "react";
import Lenis from "lenis";
import Nav from "./sections/Nav";
import Hero from "./sections/Hero";
import HowItWorks from "./sections/HowItWorks";
import Routing from "./sections/Routing";
import { Departments, FinalCta, Footer, Marquee, MobileApp, Trust } from "./sections/More";

export default function App() {
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const lenis = new Lenis({ lerp: 0.1, anchors: { offset: -80 } });
    let id = 0;
    const raf = (t: number) => {
      lenis.raf(t);
      id = requestAnimationFrame(raf);
    };
    id = requestAnimationFrame(raf);
    return () => {
      cancelAnimationFrame(id);
      lenis.destroy();
    };
  }, []);

  return (
    <>
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[100] focus:rounded-full focus:bg-ink focus:px-4 focus:py-2 focus:text-white">
        Skip to content
      </a>
      <Nav />
      <main id="main">
        <Hero />
        <Marquee />
        <HowItWorks />
        <Routing />
        <Trust />
        <Departments />
        <MobileApp />
        <FinalCta />
      </main>
      <Footer />
    </>
  );
}

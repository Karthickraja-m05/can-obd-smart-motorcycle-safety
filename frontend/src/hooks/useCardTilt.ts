import { useEffect } from "react";

const TILT_CARD_SELECTOR =
  ".card, .kpi-card, .pot-card, .gauge-card, .scenario-card, .arch-block-card";

const INTERACTIVE_SKIP_SELECTOR =
  "input, select, textarea, .pot-svg, .recharts-wrapper, .serial-console, .hw-svg-wrap";

export function useCardTilt(): void {
  useEffect(() => {
    if (typeof window === "undefined") return;
    if (
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }

    let activeCard: HTMLElement | null = null;
    let rafId: number | null = null;
    let pendingEvent: PointerEvent | null = null;

    const resetCard = (card: HTMLElement | null) => {
      if (!card) return;
      card.style.removeProperty("--tilt-x");
      card.style.removeProperty("--tilt-y");
      card.style.removeProperty("--glow-x");
      card.style.removeProperty("--glow-y");
    };

    const updateTilt = () => {
      rafId = null;
      const event = pendingEvent;
      if (!event) return;

      if (event.pointerType === "touch" || event.buttons !== 0) {
        resetCard(activeCard);
        activeCard = null;
        return;
      }

      const target = event.target as HTMLElement | null;
      if (!target) return;

      const card = target.closest(TILT_CARD_SELECTOR) as HTMLElement | null;
      if (activeCard && activeCard !== card) {
        resetCard(activeCard);
      }

      if (!card || target.closest(INTERACTIVE_SKIP_SELECTOR)) {
        if (card) resetCard(card);
        activeCard = card;
        return;
      }

      activeCard = card;
      const rect = card.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return;

      const px = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
      const py = Math.min(1, Math.max(0, (event.clientY - rect.top) / rect.height));

      // Subtle, restrained 3D tilt (max ~2.8deg) so layout & readability stay crisp
      const rotateY = ((px - 0.5) * 4.8).toFixed(2);
      const rotateX = ((0.5 - py) * 4.2).toFixed(2);

      card.style.setProperty("--tilt-x", `${rotateX}deg`);
      card.style.setProperty("--tilt-y", `${rotateY}deg`);
      card.style.setProperty("--glow-x", `${(px * 100).toFixed(1)}%`);
      card.style.setProperty("--glow-y", `${(py * 100).toFixed(1)}%`);
    };

    const onPointerMove = (event: PointerEvent) => {
      pendingEvent = event;
      if (rafId === null) {
        rafId = window.requestAnimationFrame(updateTilt);
      }
    };

    const onPointerDown = () => {
      resetCard(activeCard);
      activeCard = null;
    };

    const onWindowLeave = () => {
      resetCard(activeCard);
      activeCard = null;
    };

    document.addEventListener("pointermove", onPointerMove, { passive: true });
    document.addEventListener("pointerdown", onPointerDown, { passive: true });
    document.addEventListener("mouseleave", onWindowLeave, { passive: true });

    return () => {
      if (rafId !== null) window.cancelAnimationFrame(rafId);
      resetCard(activeCard);
      document.removeEventListener("pointermove", onPointerMove);
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("mouseleave", onWindowLeave);
    };
  }, []);
}

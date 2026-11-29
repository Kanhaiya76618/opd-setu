import type { ReactNode } from "react";
import { MotionConfig, motion, type Transition, type Variants } from "motion/react";

/** Wraps a screen so every motion child honours the OS "reduce motion" setting. */
export function MotionRoot({ children }: { children: ReactNode }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}

/** Shared motion tokens so all staff screens share one rhythm (150-400 ms, spring for spatial moves). */
export const SPRING: Transition = { type: "spring", stiffness: 420, damping: 32, mass: 0.9 };
export const SOFT_SPRING: Transition = { type: "spring", stiffness: 220, damping: 24 };
export const EASE_OUT = [0.22, 1, 0.36, 1] as const;

export const staggerParent = (stagger = 0.06, delay = 0): Variants => ({
  hidden: {},
  show: { transition: { staggerChildren: stagger, delayChildren: delay } },
});

export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 14 },
  show: { opacity: 1, y: 0, transition: { duration: 0.35, ease: EASE_OUT } },
};

export const slideIn: Variants = {
  hidden: { opacity: 0, x: -12 },
  show: { opacity: 1, x: 0, transition: { duration: 0.28, ease: EASE_OUT } },
};

/** Bar that fills with a transform (not width) so it stays on the compositor. value is 0..1. */
export function FillBar({ value, className = "", delay = 0 }: { value: number; className?: string; delay?: number }) {
  return (
    <motion.div
      className={`h-full origin-left ${className}`}
      initial={{ scaleX: 0 }}
      animate={{ scaleX: Math.max(0, Math.min(1, value)) }}
      transition={{ duration: 0.7, ease: EASE_OUT, delay }}
    />
  );
}

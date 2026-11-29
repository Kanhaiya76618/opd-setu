// Shared calm-motion tokens for the kiosk. Elderly patients: slow, gentle, never flashy.
// Reduced motion is handled globally by <MotionConfig reducedMotion="user"> in pages/Kiosk,
// and with useReducedMotion() wherever a looping or motion-value-driven animation is used.
import type { Transition, Variants } from "motion/react";

export const EASE_OUT: [number, number, number, number] = [0.22, 1, 0.36, 1];

export const SOFT_SPRING: Transition = { type: "spring", stiffness: 140, damping: 20 };
export const PRESS_SPRING: Transition = { type: "spring", stiffness: 320, damping: 24 };
export const BOUNCE_SPRING: Transition = { type: "spring", stiffness: 110, damping: 13 };

/** Stage change: soft slide + fade. Emergency (a fixed overlay) only fades. */
export const stageVariants: Variants = {
  enter: (calmFade: boolean) => ({ opacity: 0, x: calmFade ? 0 : 28 }),
  center: { opacity: 1, x: 0, transition: { duration: 0.4, ease: EASE_OUT } },
  exit: (calmFade: boolean) => ({ opacity: 0, x: calmFade ? 0 : -20, transition: { duration: 0.24, ease: "easeIn" } }),
};

export const listVariants: Variants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.07, delayChildren: 0.12 } },
};
export const itemVariants: Variants = {
  hidden: { opacity: 0, y: 14 },
  show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: EASE_OUT } },
};

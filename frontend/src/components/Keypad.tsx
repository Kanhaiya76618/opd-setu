// Big on-screen numeric keypad shared by the patient mobile screen and the staff PIN screen.
import { motion } from "motion/react";

export default function Keypad({
  onDigit,
  onBackspace,
  onClear,
  disabled,
  large,
}: {
  onDigit: (d: string) => void;
  onBackspace: () => void;
  onClear: () => void;
  disabled?: boolean;
  large?: boolean;
}) {
  const key = `flex ${large ? "min-h-16 text-3xl" : "min-h-14 text-2xl"} items-center justify-center rounded-2xl border-2 border-line bg-white font-bold text-ink shadow-sm transition-colors hover:bg-brand-50 focus-visible:outline-3 focus-visible:outline-brand-600 disabled:opacity-50`;
  return (
    <div className="grid w-full max-w-xs grid-cols-3 gap-2" role="group" aria-label="Number keypad">
      {["1", "2", "3", "4", "5", "6", "7", "8", "9"].map((d) => (
        <motion.button key={d} type="button" whileTap={{ scale: 0.94 }} disabled={disabled} className={key} onClick={() => onDigit(d)}>
          {d}
        </motion.button>
      ))}
      <motion.button type="button" whileTap={{ scale: 0.94 }} disabled={disabled} className={`${key} text-base`} onClick={onClear} aria-label="Clear all">
        Clear
      </motion.button>
      <motion.button type="button" whileTap={{ scale: 0.94 }} disabled={disabled} className={key} onClick={() => onDigit("0")}>
        0
      </motion.button>
      <motion.button type="button" whileTap={{ scale: 0.94 }} disabled={disabled} className={key} onClick={onBackspace} aria-label="Delete last digit">
        ⌫
      </motion.button>
    </div>
  );
}

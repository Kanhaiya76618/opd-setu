import { motion } from "motion/react";
import type { StatusResponse } from "../lib/api";
import { useStatus } from "../lib/useStatus";

const NAMES: Record<string, string> = {
  sarvam: "Sarvam",
  gemini: "Gemini",
  openai: "OpenAI",
  piper: "Piper (offline)",
  browser: "Browser",
  rules: "Rules",
  none: "Key not set",
};

export const NO_KEYS_HEADLINE = "Running without API keys — browser speech + rules";

/** Plain-language summary of /api/status for the banner (exported for reuse/tests). */
export function describeStatus(status: StatusResponse): { headline: string; rows: [string, string][] } {
  const { providers, keys } = status;
  const live = (Object.keys(keys) as (keyof typeof keys)[]).filter((k) => keys[k]).map((k) => NAMES[k]);
  return {
    headline: live.length === 0 ? NO_KEYS_HEADLINE : `Live providers: ${live.join(", ")}`,
    rows: [
      ["Speech recognition", providers.stt === "browser" ? "Browser (Chrome)" : NAMES[providers.stt]],
      ["Spoken replies", NAMES[providers.tts]],
      ["Free-form translation", NAMES[providers.translate]],
      ["Understanding", providers.llm === "rules" ? "Rules" : `Rules + ${NAMES[providers.llm]}`],
    ],
  };
}

export default function StatusBanner() {
  const result = useStatus();

  if (result.state === "loading") {
    return (
      <div role="status" className="rounded-2xl border-2 border-line bg-surface px-5 py-4 text-muted">
        Checking voice services…
      </div>
    );
  }

  if (result.state === "error") {
    return (
      <div role="alert" className="rounded-2xl border-2 border-danger-700 bg-danger-50 px-5 py-4 text-danger-700">
        <p className="font-semibold">Cannot reach the OPD Setu server.</p>
        <p>Start it with <code className="font-mono">docker compose up</code> and reload this page.</p>
      </div>
    );
  }

  const { headline, rows } = describeStatus(result.status);
  const noKeys = headline === NO_KEYS_HEADLINE;

  return (
    <motion.section
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      role="status"
      aria-live="polite"
      className={`rounded-2xl border-2 px-5 py-4 ${
        noKeys ? "border-warn-700/40 bg-warn-50" : "border-brand-600/40 bg-brand-50"
      }`}
    >
      <p className={`text-lg font-semibold ${noKeys ? "text-warn-700" : "text-brand-800"}`}>{headline}</p>
      <dl className="mt-2 grid grid-cols-1 gap-x-6 gap-y-1 text-base sm:grid-cols-2">
        {rows.map(([label, value]) => (
          <div key={label} className="flex flex-wrap gap-x-2">
            <dt className="text-muted">{label}:</dt>
            <dd className="font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
      {noKeys && (
        <p className="mt-2 text-sm text-muted">
          API keys are optional. Add them to <code className="font-mono">.env</code> to enable Sarvam, Gemini or
          OpenAI.
        </p>
      )}
    </motion.section>
  );
}

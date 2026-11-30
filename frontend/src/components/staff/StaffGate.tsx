// Gate for /doctor and /desk: shows the PIN screen until a staff token exists. The token is
// dropped by api.ts on a 401 staff_login_required, which brings this screen back automatically.

import { useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { motion } from "motion/react";
import Keypad from "../Keypad";
import { api, ApiError, SAFETY_COPY } from "../../lib/api";
import { setStaffToken, useStaffToken } from "../../lib/auth";
import { MotionRoot, SPRING } from "./motion";

const PIN_MAX = 8;

export function PinScreen() {
  const [pin, setPin] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    if (pin.length < 4 || busy) return;
    setBusy(true);
    setError(null);
    try {
      const r = await api.staffLogin(pin);
      setStaffToken(r.token);
    } catch (e) {
      setPin("");
      setError(e instanceof ApiError && e.status === 401 ? "Wrong PIN. Please try again." : e instanceof ApiError ? e.message : "Cannot reach the server. Is the backend running?");
    } finally {
      setBusy(false);
    }
  };

  return (
    <MotionRoot>
      <div className="flex min-h-dvh flex-col bg-slate-50">
        <header className="border-b border-line bg-white">
          <div className="mx-auto flex max-w-xl items-center px-4 py-3">
            <Link to="/" className="flex items-center gap-2 font-bold text-brand-700 no-underline">
              <img src="/favicon.svg" alt="" className="size-7" />
              OPD Setu
            </Link>
          </div>
        </header>
        <main className="mx-auto flex w-full max-w-md flex-1 flex-col items-center gap-4 px-4 py-8">
          <motion.form
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={SPRING}
            onSubmit={(e) => {
              e.preventDefault();
              void submit();
            }}
            className="flex w-full flex-col items-center gap-4 rounded-3xl border border-line bg-white p-6 shadow-card"
          >
            <h1 className="text-2xl font-extrabold">Staff login</h1>
            <p className="text-center text-sm text-muted">Doctor console and hospital desk are for hospital staff.</p>
            <div role="status" aria-label={`${pin.length} digits entered`} className="flex min-h-14 items-center gap-3 rounded-2xl border-2 border-line bg-slate-50 px-6 py-3">
              {pin.length === 0 ? (
                <span className="text-lg text-muted">Enter PIN</span>
              ) : (
                Array.from(pin).map((_, i) => <span key={i} className="size-4 rounded-full bg-brand-700" />)
              )}
            </div>
            <p className="text-sm font-semibold text-brand-800">Demo PIN: 2468</p>
            {error && (
              <p role="alert" className="w-full rounded-xl border-2 border-red-700 bg-red-50 px-4 py-2 text-center text-base font-semibold text-red-800">
                {error}
              </p>
            )}
            <Keypad
              large
              disabled={busy}
              onDigit={(d) => setPin((p) => (p.length < PIN_MAX ? p + d : p))}
              onBackspace={() => setPin((p) => p.slice(0, -1))}
              onClear={() => setPin("")}
            />
            <button
              type="submit"
              disabled={pin.length < 4 || busy}
              className="min-h-14 w-full max-w-xs rounded-2xl bg-brand-700 px-6 py-3 text-xl font-bold text-white shadow hover:bg-brand-600 disabled:opacity-50"
            >
              {busy ? "Checking…" : "Log in"}
            </button>
          </motion.form>
          <p className="text-center text-xs text-muted">{SAFETY_COPY}</p>
        </main>
      </div>
    </MotionRoot>
  );
}

export default function StaffGate({ children }: { children: ReactNode }) {
  const token = useStaffToken();
  return token ? <>{children}</> : <PinScreen />;
}

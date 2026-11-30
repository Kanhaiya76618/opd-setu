import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { motion } from "motion/react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { doctorTitle, setStaffToken, useStaffIdentity, useStaffToken } from "../../lib/auth";
import { api, SAFETY_COPY, type DepartmentId, type HospitalEvent, type QueueItem } from "../../lib/api";
import { useHospitalSocket } from "../../lib/ws";
import { PlayIcon } from "./icons";
import { MotionRoot, SPRING } from "./motion";

const NAV_DOCTOR: [string, string][] = [
  ["/doctor", "Doctor"],
  ["/board", "Board"],
  ["/kiosk", "Kiosk"],
];
const NAV_DESK: [string, string][] = [
  ["/desk", "Desk"],
  ["/board", "Board"],
  ["/kiosk", "Kiosk"],
];

/** Wide, dense frame for staff screens. */
export function StaffShell({
  title,
  subtitle,
  right,
  children,
}: {
  title: string;
  subtitle?: string;
  right?: ReactNode;
  children: ReactNode;
}) {
  const { pathname } = useLocation();
  const staffToken = useStaffToken();
  const { role, doctor } = useStaffIdentity();
  const navigate = useNavigate();
  const NAV = role === "doctor" ? NAV_DOCTOR : NAV_DESK;
  const chip =
    role === "doctor" && doctor
      ? `${doctorTitle(doctor.name)} · ${doctor.department_name.replace(/ \(.*\)/, "")} · ${doctor.room}`
      : role === "desk"
        ? "Hospital desk"
        : "Staff";
  return (
    <MotionRoot>
    <div className="flex min-h-dvh flex-col bg-surface">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-lg focus:bg-white focus:px-3 focus:py-2">
        Skip to content
      </a>
      <header className="sticky top-0 z-30 border-b border-line bg-white/95 shadow-[0_1px_0_rgb(15_23_42_/_0.02)] backdrop-blur">
        <div className="mx-auto flex max-w-[1500px] flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3">
          <Link to="/" className="flex items-center gap-2 font-bold text-brand-700 no-underline">
            <img src="/favicon.svg" alt="" className="size-8 rounded-md bg-brand-50 p-0.5" />
            <span>OPD Setu</span>
          </Link>
          <nav aria-label="Screens" className="order-3 flex w-full gap-1 rounded-xl border border-line bg-slate-50 p-1 text-sm font-semibold sm:order-none sm:w-auto">
            {NAV.map(([to, label]) => {
              const on = pathname.startsWith(to);
              return (
                <Link
                  key={to}
                  to={to}
                  aria-current={on ? "page" : undefined}
                  className={`relative inline-flex min-h-11 flex-1 items-center justify-center rounded-lg px-3 py-2 no-underline transition-colors focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-brand-600 sm:flex-none ${on ? "text-brand-800" : "text-muted hover:bg-white hover:text-ink"}`}
                >
                  {on && <motion.span layoutId="nav-pill" transition={SPRING} className="absolute inset-0 rounded-lg bg-brand-50 shadow-sm" />}
                  <span className="relative">{label}</span>
                </Link>
              );
            })}
          </nav>
          <div className="min-w-0 flex-1 sm:min-w-[10rem]">
            <h1 className="truncate text-lg font-bold leading-tight">{title}</h1>
            {subtitle && <p className="truncate text-xs text-muted">{subtitle}</p>}
          </div>
          {right}
          {staffToken && (
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span data-testid="staff-chip" className="rounded-full border border-brand-600/30 bg-brand-50 px-3 py-1 font-semibold text-brand-800">{chip}</span>
              <button type="button" onClick={() => setStaffToken(null)} className="rounded px-1.5 py-1 font-semibold text-brand-700 hover:underline focus-visible:outline-2 focus-visible:outline-brand-600">
                Switch account
              </button>
              <button
                type="button"
                onClick={() => {
                  setStaffToken(null);
                  navigate("/");
                }}
                className="rounded px-1.5 py-1 font-semibold text-brand-700 hover:underline focus-visible:outline-2 focus-visible:outline-brand-600"
              >
                Logout
              </button>
            </div>
          )}
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-[1500px] flex-1 px-4 py-5 sm:py-6">{children}</main>
      <footer className="border-t border-line bg-white">
        <p className="mx-auto max-w-[1500px] px-4 py-2 text-sm text-muted">{SAFETY_COPY}</p>
      </footer>
    </div>
    </MotionRoot>
  );
}

/** Loading placeholder; sized by className. */
export function Skeleton({ className = "h-4 w-full" }: { className?: string }) {
  return <div aria-hidden="true" className={`animate-shimmer rounded-md bg-slate-200 ${className}`} />;
}

export function SkeletonRows({ rows = 3 }: { rows?: number }) {
  return (
    <div role="status" aria-label="Loading" className="space-y-3">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex items-center gap-3">
          <Skeleton className="size-7 shrink-0 rounded-full" />
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-4 flex-1" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({ icon, title, hint }: { icon?: ReactNode; title: string; hint?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-1.5 rounded-lg border border-dashed border-line bg-slate-50/60 px-4 py-6 text-center">
      {icon && <span className="text-slate-400 [&>svg]:size-8">{icon}</span>}
      <p className="text-sm font-semibold text-slate-700">{title}</p>
      {hint && <p className="max-w-md text-xs text-muted">{hint}</p>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-lg border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-900">
      <span className="flex-1">{message}</span>
      {onRetry && (
        <button type="button" className={btnGhost} onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}

export function Card({
  title,
  right,
  children,
  className = "",
}: {
  title?: ReactNode;
  right?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`rounded-2xl border border-line bg-white shadow-card ${className}`}>
      {title && (
        <div className="flex items-center justify-between gap-2 border-b border-slate-100 px-4 py-2.5">
          <h2 className="text-[0.95rem] font-bold">{title}</h2>
          {right}
        </div>
      )}
      <div className="p-4">{children}</div>
    </section>
  );
}

const TONES = {
  gray: "bg-slate-100 text-slate-700",
  green: "bg-emerald-100 text-emerald-800",
  amber: "bg-amber-100 text-amber-800",
  red: "bg-red-100 text-red-800",
  blue: "bg-sky-100 text-sky-800",
  violet: "bg-violet-100 text-violet-800",
} as const;

export function Badge({ tone = "gray", children }: { tone?: keyof typeof TONES; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ${TONES[tone]}`}>
      {children}
    </span>
  );
}

export const btn =
  "inline-flex min-h-11 items-center justify-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-semibold transition active:scale-[0.98] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 disabled:cursor-not-allowed disabled:opacity-50";
export const btnPrimary = `${btn} bg-brand-600 text-white hover:bg-brand-700`;
export const btnGhost = `${btn} border border-line bg-white text-ink hover:bg-slate-50`;
export const btnDanger = `${btn} bg-red-700 text-white hover:bg-red-800`;

/** The "patient's own words as evidence" button: plays the recorded clip. */
export function ClipButton({ clipId, label = "Play patient's recording" }: { clipId?: string | null; label?: string }) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState(false);

  useEffect(() => () => audio.current?.pause(), []);

  if (!clipId) {
    return (
      <span
        title="No recording for this line"
        className="inline-flex size-7 shrink-0 items-center justify-center rounded-full bg-slate-100 text-slate-400"
      >
        <PlayIcon className="size-3.5" />
      </span>
    );
  }

  const toggle = () => {
    if (playing && audio.current) {
      audio.current.pause();
      setPlaying(false);
      return;
    }
    const a = new Audio(api.clipUrl(clipId));
    audio.current = a;
    a.onended = a.onpause = a.onerror = () => setPlaying(false);
    setPlaying(true);
    a.play().catch(() => setPlaying(false));
  };

  return (
    <motion.button
      type="button"
      onClick={toggle}
      aria-label={playing ? `Stop: ${label}` : label}
      aria-pressed={playing}
      title={label}
      whileTap={{ scale: 0.9 }}
      className={`relative inline-flex size-7 shrink-0 items-center justify-center rounded-full text-white transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 ${
        playing ? "bg-amber-700" : "bg-brand-600 hover:bg-brand-700"
      }`}
    >
      {playing && (
        <motion.span
          aria-hidden="true"
          className="absolute inset-0 rounded-full border-2 border-amber-500"
          initial={{ scale: 1, opacity: 0.8 }}
          animate={{ scale: 1.7, opacity: 0 }}
          transition={{ duration: 1.1, repeat: Infinity, ease: "easeOut" }}
        />
      )}
      {playing ? (
        <span className="flex h-3.5 items-end gap-[2px]" aria-hidden="true">
          {[0, 1, 2].map((i) => (
            <motion.span
              key={i}
              className="w-[3px] origin-bottom rounded-sm bg-white"
              style={{ height: "100%" }}
              animate={{ scaleY: [0.35, 1, 0.5, 0.9, 0.35] }}
              transition={{ duration: 0.9, repeat: Infinity, delay: i * 0.15, ease: "easeInOut" }}
            />
          ))}
        </span>
      ) : (
        <PlayIcon className="size-3.5" />
      )}
    </motion.button>
  );
}

export function Connection({ connected }: { connected: boolean }) {
  return (
    <span className="flex items-center gap-1.5 text-xs font-medium text-muted" role="status">
      <span className={`size-2.5 rounded-full ${connected ? "bg-emerald-500" : "bg-red-500"}`} />
      {connected ? "Live" : "Reconnecting…"}
    </span>
  );
}

export function timeOf(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

/** Queue items (optionally for one department), refreshed on queue/token websocket events. */
export function useQueue(department?: DepartmentId): { items: QueueItem[]; connected: boolean; error: string | null; reload: () => void } {
  const [items, setItems] = useState<QueueItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const reload = useCallback(() => {
    api.getQueue(department).then(
      (q) => {
        setItems(q);
        setError(null);
      },
      (e: unknown) => setError(e instanceof Error ? e.message : "Cannot load queue"),
    );
  }, [department]);

  useEffect(() => {
    reload();
    const t = window.setInterval(reload, 15000);
    return () => window.clearInterval(t);
  }, [reload]);

  const { connected } = useHospitalSocket((ev: HospitalEvent) => {
    if (ev.type === "queue.updated" || ev.type === "token.called") reload();
  });
  return { items, connected, error, reload };
}

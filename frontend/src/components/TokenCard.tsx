import { DEPARTMENTS, type DepartmentId, type TokenStatus } from "../lib/api";
import { DEPT_ICONS } from "./staff/icons";

const STATUS: Record<TokenStatus, { label: string; cls: string }> = {
  waiting: { label: "Waiting", cls: "bg-slate-100 text-slate-700" },
  called: { label: "Called", cls: "bg-emerald-100 text-emerald-800" },
  done: { label: "Done", cls: "bg-slate-200 text-slate-700" },
};

interface TokenCardProps {
  token: string;
  department: DepartmentId;
  room: string;
  status?: TokenStatus;
  /** "lg" for the waiting-hall TV. */
  size?: "sm" | "lg";
  highlight?: boolean;
}

/** Token with department and room, e.g. DN-012 / Dental / Room 4. */
export default function TokenCard({ token, department, room, status, size = "sm", highlight }: TokenCardProps) {
  const Icon = DEPT_ICONS[department];
  const lg = size === "lg";
  return (
    <div
      className={`flex items-center rounded-2xl border-2 ${
        highlight ? "border-brand-600 bg-brand-50" : "border-line bg-white"
      } ${lg ? "gap-6 p-6" : "gap-3 p-3"}`}
    >
      <Icon className={`${lg ? "size-16" : "size-8"} shrink-0 text-brand-700`} />
      <div className="min-w-0 flex-1">
        <p className={`font-sans font-extrabold leading-none tracking-tight tnum ${lg ? "text-7xl" : "text-2xl"}`}>{token}</p>
        {/* Department may truncate; the room never does (it is what the patient walks to). */}
        <p className={`mt-1 flex min-w-0 items-baseline gap-1.5 text-muted ${lg ? "text-3xl" : "text-sm"}`}>
          <span className="min-w-0 truncate" title={DEPARTMENTS[department].name}>{DEPARTMENTS[department].name.replace(/ \(.*\)/, "")}</span>
          <span aria-hidden="true">·</span>
          <strong className="shrink-0 whitespace-nowrap text-ink">{room}</strong>
        </p>
      </div>
      {status && (
        <span className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS[status].cls}`}>
          {STATUS[status].label}
        </span>
      )}
    </div>
  );
}

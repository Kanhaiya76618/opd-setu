// Inline SVG icons for the kiosk. Decorative: always paired with visible native text.
import type { SVGProps } from "react";
import type { DepartmentId } from "../../lib/api";

type P = SVGProps<SVGSVGElement>;

function Base(props: P) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      {...props}
    />
  );
}

export const CheckIcon = (p: P) => (
  <Base {...p}>
    <path d="M4 12.5l5 5L20 6.5" />
  </Base>
);
export const CrossIcon = (p: P) => (
  <Base {...p}>
    <path d="M6 6l12 12M18 6L6 18" />
  </Base>
);
export const PencilIcon = (p: P) => (
  <Base {...p}>
    <path d="M4 20l1-4L16.5 4.5a2 2 0 0 1 3 3L8 19l-4 1z" />
  </Base>
);
export const AlertIcon = (p: P) => (
  <Base {...p}>
    <path d="M12 3l10 18H2L12 3z" />
    <path d="M12 10v5M12 18v.01" />
  </Base>
);
export const MicIcon = (p: P) => (
  <Base {...p}>
    <rect x="9" y="3" width="6" height="11" rx="3" />
    <path d="M5 11a7 7 0 0 0 14 0M12 18v3M8 21h8" />
  </Base>
);
export const KeyboardIcon = (p: P) => (
  <Base {...p}>
    <rect x="2" y="6" width="20" height="12" rx="2" />
    <path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10" />
  </Base>
);
export const SpeakerIcon = (p: P) => (
  <Base {...p}>
    <path d="M4 9v6h4l5 4V5L8 9H4z" />
    <path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12" />
  </Base>
);
export const SpeakerOffIcon = (p: P) => (
  <Base {...p}>
    <path d="M4 9v6h4l5 4V5L8 9H4z" />
    <path d="M17 9l5 6M22 9l-5 6" />
  </Base>
);
export const PersonIcon = (p: P) => (
  <Base {...p}>
    <circle cx="12" cy="8" r="4" />
    <path d="M4 21a8 8 0 0 1 16 0" />
  </Base>
);
export const CalendarIcon = (p: P) => (
  <Base {...p}>
    <rect x="3" y="5" width="18" height="16" rx="2" />
    <path d="M3 10h18M8 3v4M16 3v4" />
  </Base>
);
export const ChatIcon = (p: P) => (
  <Base {...p}>
    <path d="M4 5h16v11H9l-5 4V5z" />
    <path d="M8 9h8M8 12h5" />
  </Base>
);
export const GaugeIcon = (p: P) => (
  <Base {...p}>
    <path d="M4 17a8 8 0 1 1 16 0" />
    <path d="M12 17l4-6" />
  </Base>
);
export const PillIcon = (p: P) => (
  <Base {...p}>
    <rect x="2.5" y="8.5" width="19" height="7" rx="3.5" transform="rotate(-35 12 12)" />
    <path d="M9.5 8.8l5 6.4" />
  </Base>
);
export const AllergyIcon = (p: P) => (
  <Base {...p}>
    <circle cx="12" cy="12" r="9" />
    <path d="M8 8l8 8" />
    <path d="M9 14.5a3 3 0 0 1 6 0" opacity=".0" />
  </Base>
);
export const ShieldIcon = (p: P) => (
  <Base {...p}>
    <path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6l8-3z" />
    <path d="M8.5 12l2.5 2.5L16 9.5" />
  </Base>
);
export const DocIcon = (p: P) => (
  <Base {...p}>
    <path d="M6 3h8l4 4v14H6V3z" />
    <path d="M14 3v4h4M9 12h6M9 16h6" />
  </Base>
);
export const PrinterIcon = (p: P) => (
  <Base {...p}>
    <path d="M7 9V3h10v6M7 17H4v-7h16v7h-3" />
    <rect x="7" y="14" width="10" height="7" />
  </Base>
);
export const TraceIcon = (p: P) => (
  <Base {...p}>
    <circle cx="5" cy="6" r="2" />
    <circle cx="19" cy="12" r="2" />
    <circle cx="5" cy="18" r="2" />
    <path d="M7 6h5a3 3 0 0 1 3 3v0a3 3 0 0 0 2 3M7 18h5a3 3 0 0 0 3-3v0" />
  </Base>
);
export const PlayIcon = (p: P) => (
  <Base {...p}>
    <path d="M7 4l13 8-13 8V4z" />
  </Base>
);
export const ChevronIcon = (p: P) => (
  <Base {...p}>
    <path d="M6 9l6 6 6-6" />
  </Base>
);
export const SnailIcon = (p: P) => (
  <Base {...p}>
    <circle cx="11" cy="12" r="5" />
    <circle cx="11" cy="12" r="2" />
    <path d="M3 19h15a3 3 0 0 0 3-3v-3M18 10l1-4M21 10l1-3" />
  </Base>
);

// --- medicine timing ---
export const SunriseIcon = (p: P) => (
  <Base {...p}>
    <path d="M3 18h18M6 18a6 6 0 0 1 12 0M12 5v3M4.5 9.5l2 2M19.5 9.5l-2 2" />
  </Base>
);
export const SunIcon = (p: P) => (
  <Base {...p}>
    <circle cx="12" cy="12" r="4.5" />
    <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1" />
  </Base>
);
export const MoonIcon = (p: P) => (
  <Base {...p}>
    <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />
    <path d="M16 4v3M14.5 5.5h3" />
  </Base>
);
export const PlateIcon = (p: P) => (
  <Base {...p}>
    <circle cx="12" cy="12" r="6" />
    <circle cx="12" cy="12" r="2.5" />
    <path d="M3 4v6a1.5 1.5 0 0 0 3 0V4M4.5 4v16M21 4c-2 1-2.5 4-2.5 7h2.5v9" />
  </Base>
);
export const ArrowLeftIcon = (p: P) => (
  <Base {...p}>
    <path d="M20 12H5M11 6l-6 6 6 6" />
  </Base>
);
export const ArrowRightIcon = (p: P) => (
  <Base {...p}>
    <path d="M4 12h15M13 6l6 6-6 6" />
  </Base>
);

// --- departments ---
export const ToothIcon = (p: P) => (
  <Base {...p}>
    <path d="M7 3c-2.5 0-4 2-4 4.5 0 3 1.5 4.5 2 7 .5 2.5 1 6.5 2.5 6.5S9.5 16 12 16s1.5 5 3.5 5 2-4 2.5-6.5c.5-2.5 2-4 2-7C20 5 18.5 3 16 3c-1.5 0-2.5.8-4 .8S8.5 3 7 3z" />
  </Base>
);
export const HandIcon = (p: P) => (
  <Base {...p}>
    <path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V12M11 11V4a1.5 1.5 0 0 1 3 0v8M14 11V5.5a1.5 1.5 0 0 1 3 0V14" />
    <path d="M8 13l-1.5-2a1.5 1.5 0 0 0-2.4 1.8L7 18a6 6 0 0 0 5 3h1.5a4.5 4.5 0 0 0 4.5-4.5V12" />
  </Base>
);
export const EarIcon = (p: P) => (
  <Base {...p}>
    <path d="M7 10a5 5 0 0 1 10 0c0 3-2 3.5-2.5 6a3.5 3.5 0 0 1-6.5 1.5" />
    <path d="M10 10a2 2 0 0 1 4 0c0 1.2-1 1.5-1.4 2.2" />
  </Base>
);
export const EyeIcon = (p: P) => (
  <Base {...p}>
    <path d="M2 12s3.7-6.5 10-6.5S22 12 22 12s-3.7 6.5-10 6.5S2 12 2 12z" />
    <circle cx="12" cy="12" r="3" />
  </Base>
);
export const BoneIcon = (p: P) => (
  <Base {...p}>
    <path d="M7 4.5A2.5 2.5 0 0 0 3.5 7c0 1 .6 1.8 1.5 2.2L14.8 19c.4.8 1.2 1.5 2.2 1.5A2.5 2.5 0 0 0 20.5 17c0-1-.6-1.8-1.5-2.2L9.2 5C8.8 4.8 7.9 4.5 7 4.5z" />
  </Base>
);
export const ChildIcon = (p: P) => (
  <Base {...p}>
    <circle cx="12" cy="6" r="3" />
    <path d="M6 21v-5a6 6 0 0 1 12 0v5M9 21v-3M15 21v-3" />
  </Base>
);
export const MotherIcon = (p: P) => (
  <Base {...p}>
    <circle cx="11" cy="5" r="2.5" />
    <path d="M8 21v-6c-1.5-1-2-3-1.5-5a4.5 4.5 0 0 1 9 0c0 2.5-1.5 3.5-2.5 5.5V21" />
    <path d="M14 14a3.5 3.5 0 0 0 0-5" />
  </Base>
);
export const StethIcon = (p: P) => (
  <Base {...p}>
    <path d="M6 3v6a5 5 0 0 0 10 0V3M6 3H4M16 3h2" />
    <path d="M11 14v2a5 5 0 0 0 10 0v-2" />
    <circle cx="21" cy="12" r="2" />
  </Base>
);

export function DeptIcon({ id, ...p }: P & { id: DepartmentId }) {
  switch (id) {
    case "dental":
      return <ToothIcon {...p} />;
    case "derm":
      return <HandIcon {...p} />;
    case "ent":
      return <EarIcon {...p} />;
    case "eye":
      return <EyeIcon {...p} />;
    case "ortho":
      return <BoneIcon {...p} />;
    case "paeds":
      return <ChildIcon {...p} />;
    case "obg":
      return <MotherIcon {...p} />;
    default:
      return <StethIcon {...p} />;
  }
}

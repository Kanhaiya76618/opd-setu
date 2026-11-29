// Inline SVG icons for the staff screens (decorative; always paired with text or aria-label).
import type { ComponentType, SVGProps } from "react";
import type { DepartmentId } from "../../lib/api";
import { StethoscopeIcon } from "../Icons";

export type IconProps = SVGProps<SVGSVGElement>;

function Base(props: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      {...props}
    />
  );
}

export const PlayIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M7 4.5v15l12-7.5z" fill="currentColor" />
  </Base>
);
export const StopIcon = (p: IconProps) => (
  <Base {...p}>
    <rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor" />
  </Base>
);
export const SunriseIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M6 17a6 6 0 0 1 12 0M12 4v4M4.900 9.900l1.400 1.400M19.100 9.900l-1.400 1.400M2 17h20M8 21h8" />
  </Base>
);
export const SunIcon = (p: IconProps) => (
  <Base {...p}>
    <circle cx="12" cy="12" r="4.500" />
    <path d="M12 2v2.500M12 19.500V22M2 12h2.500M19.500 12H22M4.900 4.900l1.800 1.800M17.300 17.300l1.800 1.800M4.900 19.100l1.800-1.800M17.300 6.700l1.800-1.800" />
  </Base>
);
export const MoonIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M20 14.500A8 8 0 0 1 9.500 4 8 8 0 1 0 20 14.500z" />
  </Base>
);
export const AlertIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M12 3 2 20h20L12 3zM12 10v4.500M12 17.500v.01" />
  </Base>
);
export const BellIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4l2-2zM10 21h4" />
  </Base>
);
export const VolumeIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M4 9h4l5-4v14l-5-4H4zM16.500 8.500a5 5 0 0 1 0 7M19 6a8.500 8.500 0 0 1 0 12" />
  </Base>
);
export const PrintIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M7 9V3h10v6M7 17H4v-7h16v7h-3M7 14h10v7H7z" />
  </Base>
);
export const PlusIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M12 5v14M5 12h14" />
  </Base>
);
export const TrashIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6" />
  </Base>
);
export const CheckIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M5 12.500l4.500 4.500L19 7.500" />
  </Base>
);

const ToothIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M7.500 3C5 3 3.500 5 3.500 7.500c0 3 1.500 4 2 7 .3 2 .7 6.500 2 6.500s1.700-4.500 3.500-4.500 2.200 4.500 3.500 4.500 1.700-4.500 2-6.500c.5-3 2-4 2-7C18.500 5 17 3 14.500 3c-1.800 0-2.500 1-3.500 1S9.300 3 7.500 3z" />
  </Base>
);
const EyeIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" />
    <circle cx="12" cy="12" r="3" />
  </Base>
);
const EarIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M6 9a6 6 0 0 1 12 0c0 4-3 4.500-3 8a3 3 0 0 1-6 0M9.500 9a2.500 2.500 0 0 1 5 0" />
  </Base>
);
const BoneIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M7 7a2.500 2.500 0 1 0-3.500-3.500A2.500 2.500 0 0 0 7 7zm0 0 10 10m0 0a2.500 2.500 0 1 0 3.500 3.500A2.500 2.500 0 0 0 17 17zM4 7l3-3M17 20l3-3" />
  </Base>
);
const DropIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M12 3s6 6.500 6 11a6 6 0 0 1-12 0c0-4.500 6-11 6-11z" />
  </Base>
);
const BabyIcon = (p: IconProps) => (
  <Base {...p}>
    <circle cx="12" cy="12" r="9" />
    <path d="M8.500 14.500a4.500 4.500 0 0 0 7 0M9 10v.01M15 10v.01M12 3c1 1.500 2.500 1.500 3 1" />
  </Base>
);
const HeartIcon = (p: IconProps) => (
  <Base {...p}>
    <path d="M12 20s-8-5-8-11a4.500 4.500 0 0 1 8-2.500A4.500 4.500 0 0 1 20 9c0 6-8 11-8 11z" />
  </Base>
);

export const DEPT_ICONS: Record<DepartmentId, ComponentType<IconProps>> = {
  general: StethoscopeIcon,
  paeds: BabyIcon,
  ent: EarIcon,
  dental: ToothIcon,
  eye: EyeIcon,
  derm: DropIcon,
  ortho: BoneIcon,
  obg: HeartIcon,
};

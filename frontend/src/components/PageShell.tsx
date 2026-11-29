import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { SAFETY_COPY } from "../lib/api";
import { MotionRoot } from "./staff/motion";

interface PageShellProps {
  title: string;
  /** Optional native-language subtitle, e.g. <span lang="ta">…</span>. */
  subtitle?: ReactNode;
  children: ReactNode;
}

/** Common page frame: header with a home link, main content, safety footer. */
export default function PageShell({ title, subtitle, children }: PageShellProps) {
  return (
    <MotionRoot>
    <div className="flex min-h-dvh flex-col">
      <header className="border-b-2 border-line bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
          <Link to="/" className="flex items-center gap-2 text-xl font-bold text-brand-700 no-underline">
            <img src="/favicon.svg" alt="" className="size-8" />
            OPD Setu
          </Link>
          <div className="flex flex-col">
            <h1 className="text-2xl font-bold leading-tight">{title}</h1>
            {subtitle && <p className="text-lg text-muted">{subtitle}</p>}
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">{children}</main>
      <footer className="border-t-2 border-line bg-surface">
        <p className="mx-auto max-w-6xl px-4 py-3 text-base text-muted sm:px-6">{SAFETY_COPY}</p>
      </footer>
    </div>
    </MotionRoot>
  );
}

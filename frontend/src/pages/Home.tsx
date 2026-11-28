import type { ComponentType, ReactNode, SVGProps } from "react";
import { Link } from "react-router-dom";
import { BoardIcon, DeskIcon, MicIcon, StethoscopeIcon } from "../components/Icons";
import StatusBanner from "../components/StatusBanner";
import { SAFETY_COPY } from "../lib/api";

interface Role {
  to: string;
  title: string;
  native?: ReactNode;
  description: string;
  Icon: ComponentType<SVGProps<SVGSVGElement>>;
}

const ROLES: Role[] = [
  {
    to: "/kiosk",
    title: "Patient kiosk",
    native: (
      <>
        <span lang="ta">நோயாளர் பதிவு</span> · <span lang="hi">मरीज़ पंजीकरण</span>
      </>
    ),
    description: "Speak in Tamil, Hindi or English. Describe the problem and get a token for the right OPD.",
    Icon: MicIcon,
  },
  {
    to: "/doctor",
    title: "Doctor console",
    description: "Department queue, one-screen English summary, live interpretation and prescription teach-back.",
    Icon: StethoscopeIcon,
  },
  {
    to: "/desk",
    title: "Hospital desk",
    description: "Red-flag alerts, cases that need review, scheme eligibility and voice grievances.",
    Icon: DeskIcon,
  },
  {
    to: "/board",
    title: "Waiting-hall board",
    native: (
      <>
        <span lang="ta">காத்திருப்பு அறை</span> · <span lang="hi">प्रतीक्षा कक्ष</span>
      </>
    ),
    description: "Token calls shown and announced in Tamil, Hindi and English.",
    Icon: BoardIcon,
  },
];

export default function Home() {
  return (
    <div className="flex min-h-dvh flex-col">
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6">
        <header className="mb-6 flex flex-wrap items-center gap-4">
          <img src="/favicon.svg" alt="" className="size-14" />
          <div>
            <h1 className="text-4xl font-bold text-brand-700">OPD Setu</h1>
            <p className="text-xl">Speak in your language. Reach the right doctor.</p>
            <p className="text-lg text-muted">
              <span lang="ta">உங்கள் மொழியில் பேசுங்கள்.</span> ·{" "}
              <span lang="hi">अपनी भाषा में बोलिए।</span>
            </p>
          </div>
        </header>

        <StatusBanner />

        <nav aria-label="Choose a screen" className="mt-8">
          <ul className="grid grid-cols-1 gap-5 md:grid-cols-2">
            {ROLES.map(({ to, title, native, description, Icon }) => (
              <li key={to}>
                <Link
                  to={to}
                  className="group flex h-full gap-4 rounded-2xl border-2 border-line bg-white p-6 text-ink no-underline shadow-sm transition hover:border-brand-600 hover:bg-brand-50"
                >
                  <Icon className="size-12 shrink-0 text-brand-700" />
                  <span className="flex flex-col gap-1">
                    <span className="text-2xl font-bold group-hover:text-brand-800">{title}</span>
                    {native && <span className="text-lg text-muted">{native}</span>}
                    <span className="text-lg">{description}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </main>

      <footer className="border-t-2 border-line bg-surface">
        <p className="mx-auto max-w-6xl px-4 py-4 text-base text-muted sm:px-6">
          {SAFETY_COPY} Open this page at <strong>http://localhost:8000</strong> in Chrome so the microphone works.
        </p>
      </footer>
    </div>
  );
}

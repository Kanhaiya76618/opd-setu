interface PlaceholderProps {
  /** What this screen will do, one line each (shown as a checklist). */
  plan: string[];
  section: string;
}

/** Temporary body for screens that feature agents have not built yet. */
export default function Placeholder({ plan, section }: PlaceholderProps) {
  return (
    <section className="rounded-2xl border-2 border-dashed border-line bg-surface p-6">
      <p className="text-lg font-semibold">This screen is being built.</p>
      <ul className="mt-3 list-disc space-y-1 pl-6 text-lg">
        {plan.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      <p className="mt-4 text-base text-muted">Contract: docs/ARCHITECTURE.md {section}</p>
    </section>
  );
}

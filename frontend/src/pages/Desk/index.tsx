import PageShell from "../../components/PageShell";
import Placeholder from "../../components/Placeholder";

// Hospital / civic desk (docs/ARCHITECTURE.md section 2, steps 2, 3 and 5). TODO(desk agent).
export default function Desk() {
  return (
    <PageShell title="Hospital desk">
      <Placeholder
        section="section 2 (steps 2, 3, 5)"
        plan={[
          "Live red-flag alerts (redflag.alert)",
          "Cases routed to General Medicine for review",
          "Scheme eligibility checks (PM-JAY / CMCHIS)",
          "Voice grievances with a completeness checklist",
        ]}
      />
    </PageShell>
  );
}

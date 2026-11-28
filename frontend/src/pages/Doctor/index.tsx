import PageShell from "../../components/PageShell";
import Placeholder from "../../components/Placeholder";

// Doctor console (docs/ARCHITECTURE.md section 2, steps 6-8). TODO(doctor agent).
export default function Doctor() {
  return (
    <PageShell title="Doctor console">
      <Placeholder
        section="section 2 (steps 6-8)"
        plan={[
          "Department queue with needs-review flags",
          "One-screen English summary with the original transcript",
          "Consult mode: patient speech to English captions; doctor speech spoken in the patient's language",
          "Prescription plan and teach-back result",
          "Agent trace panel",
        ]}
      />
    </PageShell>
  );
}

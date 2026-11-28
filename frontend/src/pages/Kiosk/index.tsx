import PageShell from "../../components/PageShell";
import Placeholder from "../../components/Placeholder";

// Patient kiosk (docs/ARCHITECTURE.md section 2, steps 1-5). TODO(kiosk agent).
export default function Kiosk() {
  return (
    <PageShell
      title="Patient kiosk"
      subtitle={
        <>
          <span lang="ta">நோயாளர் பதிவு</span> · <span lang="hi">मरीज़ पंजीकरण</span>
        </>
      }
    >
      <Placeholder
        section="section 2 (steps 1-5)"
        plan={[
          "Pick or say a language: Tamil, Hindi, English",
          "Spoken consent, name, problem, up to 5 follow-up questions",
          "Read-back in the patient's language; confirm or correct by voice",
          "Emergency screen for red flags (Counter 1)",
          "Token and room, spoken and shown; civic offers while waiting",
          "Sample patients for demos without a microphone",
        ]}
      />
    </PageShell>
  );
}

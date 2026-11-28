import PageShell from "../../components/PageShell";
import Placeholder from "../../components/Placeholder";

// Waiting-hall board (docs/ARCHITECTURE.md section 2, step 4). TODO(board agent).
export default function Board() {
  return (
    <PageShell
      title="Waiting-hall board"
      subtitle={
        <>
          <span lang="ta">காத்திருப்பு அறை</span> · <span lang="hi">प्रतीक्षा कक्ष</span>
        </>
      }
    >
      <Placeholder
        section="section 2 (step 4)"
        plan={[
          "Now calling: token, department and room in large type",
          "Announcement in Tamil, Hindi and English on token.called",
          "Waiting list per department",
        ]}
      />
    </PageShell>
  );
}

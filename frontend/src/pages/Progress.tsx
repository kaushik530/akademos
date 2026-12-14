import AppShell from "../components/layout/AppShell";
import StatusPanel from "../components/ui/StatusPanel";

export default function Progress() {
  return (
    <AppShell title="Progress" eyebrow="MASTERY & RETENTION">
      <StatusPanel
        variant="info"
        title="Progress analytics are not connected yet"
        message="There is no overall mastery percentage to show. Akademos reports concept-level mastery labels from the assessment evidence; aggregate analytics, study time and review scheduling arrive in a later milestone."
      />
    </AppShell>
  );
}

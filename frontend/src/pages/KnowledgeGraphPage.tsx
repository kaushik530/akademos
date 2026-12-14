import AppShell from "../components/layout/AppShell";
import StatusPanel from "../components/ui/StatusPanel";

export default function KnowledgeGraphPage() {
  return (
    <AppShell title="Knowledge graph" eyebrow="LEARNER MODEL">
      <div className="graph-page-head">
        <div>
          <h2>DSA concept map</h2>
          <p>
            The prerequisite graph exists on the server. It is not yet exposed to
            the frontend, so no concept counts or mastery values are shown here.
          </p>
        </div>
      </div>

      <StatusPanel
        variant="info"
        title="Knowledge graph visualisation is not connected yet"
        message="The previous graph rendered a hardcoded DBMS sample. It has been removed rather than presenting invented prerequisites as your learner model."
      />
    </AppShell>
  );
}

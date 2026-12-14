import AppShell from "../components/layout/AppShell";
import StatusPanel from "../components/ui/StatusPanel";

export default function Resources() {
  return (
    <AppShell title="Resources" eyebrow="YOUR MATERIAL">
      <div className="resource-head">
        <div>
          <h2>Learning sources</h2>
          <p>
            Uploaded notes, books and slides will ground future lessons. Upload and
            indexing are not part of this milestone.
          </p>
        </div>
      </div>

      <StatusPanel
        variant="info"
        title="Resources are not connected yet"
        message="No files have been uploaded and none are listed. The previous resource cards were sample data and have been removed."
      />
    </AppShell>
  );
}

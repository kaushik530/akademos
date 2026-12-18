import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import AppShell from "../components/layout/AppShell";
import StatusPanel from "../components/ui/StatusPanel";

export default function Roadmap() {
  return (
    <AppShell title="Roadmap" eyebrow="ADAPTIVE PATH">
      <StatusPanel
        variant="info"
        title="The adaptive roadmap is not connected yet"
        message="Recommendation ranking, prerequisite diagnosis and roadmap generation are later milestones. The previous roadmap cards showed invented concepts, mastery percentages and study times, so they have been removed."
      />
      <section className="panel">
        <div className="panel-head">
          <div>
            <span className="eyebrow">NEXT STEP</span>
            <h3>Assessment evidence comes first</h3>
          </div>
        </div>
        <p className="panel-copy">
          Your assessment answers already update mastery labels on the server. The
          roadmap will be built from that evidence once the recommendation API
          exists.
        </p>
        <Link to="/assessment" className="primary-btn">
          Continue assessment <ArrowRight size={15} />
        </Link>
      </section>
    </AppShell>
  );
}

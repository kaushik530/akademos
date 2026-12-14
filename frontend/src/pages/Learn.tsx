import { Link, useParams } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import AppShell from "../components/layout/AppShell";
import StatusPanel from "../components/ui/StatusPanel";

export default function Learn() {
  const { conceptId } = useParams();

  return (
    <AppShell title="Learning session" eyebrow="CONCEPT CONTENT">
      <StatusPanel
        variant="info"
        title="Lesson content is not connected yet"
        message={`Learning material for “${conceptId ?? "this concept"}” will be generated from validated content in a later milestone. The previous lesson text and mastery figures were hardcoded samples and have been removed.`}
      />
      <section className="panel">
        <div className="panel-head">
          <div>
            <span className="eyebrow">AVAILABLE NOW</span>
            <h3>Check your understanding</h3>
          </div>
        </div>
        <p className="panel-copy">
          The diagnostic assessment uses real questions and server-side grading, so
          it is the only learning surface connected today.
        </p>
        <Link to="/assessment" className="primary-btn">
          Open assessment <ArrowRight size={15} />
        </Link>
      </section>
    </AppShell>
  );
}

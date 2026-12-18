import { ArrowRight, ClipboardCheck } from "lucide-react";
import { Link } from "react-router-dom";
import AppShell from "../components/layout/AppShell";
import StatusPanel from "../components/ui/StatusPanel";
import { useAuth } from "../context/AuthContext";

export default function Dashboard() {
  const { user } = useAuth();
  const firstName = user?.name.trim().split(/\s+/)[0] ?? "";

  return (
    <AppShell title="Overview" eyebrow="YOUR LEARNING PLAN">
      <div className="welcome-row">
        <div>
          <h2>{firstName ? `Welcome, ${firstName}.` : "Welcome."}</h2>
          <p>
            Your account is connected to the Akademos API. Overview metrics appear
            once the dashboard endpoint exists.
          </p>
        </div>
        <Link to="/assessment" className="secondary-btn">
          Start assessment <ArrowRight size={15} />
        </Link>
      </div>

      <StatusPanel
        variant="info"
        title="Overview is not connected yet"
        message="Mastery, roadmap, schedule and progress widgets were placeholder data in the previous frontend. They are removed rather than estimated, and will read real learner data once their APIs are built."
      />

      <section className="panel">
        <div className="panel-head">
          <div>
            <span className="eyebrow">AVAILABLE NOW</span>
            <h3>Diagnostic assessment</h3>
          </div>
          <ClipboardCheck size={18} />
        </div>
        <p className="panel-copy">
          Answer real questions from the validated question bank. Every submission
          is graded by the server and updates the primary knowledge component's
          mastery label.
        </p>
        <Link to="/assessment" className="primary-btn">
          Continue assessment <ArrowRight size={15} />
        </Link>
      </section>
    </AppShell>
  );
}

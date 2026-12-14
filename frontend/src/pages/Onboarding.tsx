import { ArrowRight } from "lucide-react";
import { useNavigate } from "react-router-dom";

const STEPS = ["Subject", "Goal", "Proficiency", "Schedule", "Resources"];

export default function Onboarding() {
  const navigate = useNavigate();

  return (
    <div className="onboarding">
      <header className="onboard-head">
        <div className="logo">
          <span className="logo-mark">A</span>
          <span>
            akadem<span className="logo-accent">o</span>s
          </span>
        </div>
        <div className="stepper">
          {STEPS.map((label, index) => (
            <div className="stepper-item" key={label}>
              <span>{index + 1}</span>
              {label}
            </div>
          ))}
        </div>
        <span className="save">Not saved yet</span>
      </header>

      <main className="onboard-main">
        <div className="onboard-intro">
          <span className="eyebrow">SET UP YOUR LEARNING PATH</span>
          <h1>Onboarding is not connected yet.</h1>
          <p>
            Goal, proficiency, schedule and resource selection will be saved to
            your account in the next milestone. Because nothing entered here is
            stored, no setup form is shown — and no placeholder choices are
            recorded on your behalf.
          </p>
        </div>

        <div className="onboard-card">
          <div className="onboard-placeholder">
            <strong>What is real today</strong>
            <ul>
              <li>Signup and login against the Akademos API.</li>
              <li>Diagnostic questions selected on the server.</li>
              <li>Server-graded feedback with mastery labels.</li>
            </ul>

            <strong>What is not available yet</strong>
            <ul>
              <li>Persisted goal, proficiency, schedule and study days.</li>
              <li>Resource uploads and generated roadmaps.</li>
            </ul>
          </div>

          <div className="onboard-foot">
            <span />
            <button className="primary-btn" onClick={() => navigate("/assessment")}>
              Go to assessment <ArrowRight size={15} />
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}

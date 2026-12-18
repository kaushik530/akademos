import Badge from "./Badge";

type BadgeTone = "neutral" | "good" | "warn" | "dark";

/**
 * Display text for the backend's canonical mastery labels.
 * The frontend never derives a label from probabilities or answer counts.
 */
const LABEL_DISPLAY: Record<string, { text: string; tone: BadgeTone }> = {
  no_evidence: { text: "No evidence yet", tone: "neutral" },
  needs_practice: { text: "Needs practice", tone: "warn" },
  unclear: { text: "Unclear", tone: "neutral" },
  looks_solid: { text: "Looks solid", tone: "good" },
};

export default function MasteryLabel({
  label,
  prefix = "MASTERY",
}: {
  label?: string | null;
  prefix?: string;
}) {
  const entry = typeof label === "string" ? LABEL_DISPLAY[label] : undefined;

  return (
    <span className="mastery-label">
      <span className="micro">{prefix}</span>
      <Badge tone={entry ? entry.tone : "neutral"}>{entry ? entry.text : "Not available"}</Badge>
    </span>
  );
}

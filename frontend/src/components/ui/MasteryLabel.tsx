import Badge from "./Badge";

type BadgeTone = "neutral" | "good" | "warn" | "dark";

/**
 * Display text for the backend's canonical mastery labels.
 * The frontend never derives a label from probabilities or answer counts.
 */
const LABEL_DISPLAY: Record<string, { text: string; tone: BadgeTone }> = {
  no_evidence: { text: "No evidence yet", tone: "neutral" },
  needs_practice: { text: "Needs practice", tone: "warn" },
  unclear: { text: "Not enough evidence", tone: "neutral" },
  looks_solid: { text: "Looks solid", tone: "good" },
};

export default function MasteryLabel({
  label,
  prefix = "Your current understanding",
  totalAnswers,
}: {
  label?: string | null;
  prefix?: string;
  totalAnswers?: number;
}) {
  let entry = typeof label === "string" ? LABEL_DISPLAY[label] : undefined;
  if (label === "no_evidence") {
    const count = totalAnswers ?? 0;
    const text =
      count === 0
        ? "Not assessed yet"
        : count === 1
          ? "More answers needed"
          : "No evidence yet";
    entry = { text, tone: "neutral" };
  }

  return (
    <span className="mastery-label">
      <span className="micro">{prefix}</span>
      <Badge tone={entry ? entry.tone : "neutral"}>
        {entry ? entry.text : "Not available"}
      </Badge>
    </span>
  );
}

import { CURRICULUM_SCOPES } from "../../lib/curriculum";
import type { CurriculumScope } from "../../types";

export default function ScopeToggle({
  value,
  onChange,
  disabled = false,
}: {
  value: CurriculumScope | null;
  onChange: (scope: CurriculumScope) => void;
  disabled?: boolean;
}) {
  return (
    <div className="scope-toggle" role="group" aria-label="Curriculum scope">
      {CURRICULUM_SCOPES.map((scope) => (
        <button
          key={scope.value}
          type="button"
          className={value === scope.value ? "active" : ""}
          aria-pressed={value === scope.value}
          disabled={disabled}
          onClick={() => onChange(scope.value)}
        >
          {scope.label}
        </button>
      ))}
    </div>
  );
}

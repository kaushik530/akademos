import { ArrowUpRight, BookOpen, Clock3, Search } from "lucide-react";
import type { GraphKC, KnowledgeGraph } from "../../types";

export default function GraphInspector({
  kc,
  graph,
  onOpenConcept,
  onInvestigate,
}: {
  kc: GraphKC | null;
  graph: KnowledgeGraph;
  onOpenConcept: (kcId: string) => void;
  onInvestigate: (kcId: string) => void;
}) {
  if (!kc) {
    return (
      <aside className="kgw-inspector kgw-inspector--empty">
        <span className="micro">Concept details</span>
        <h2>Select a concept</h2>
        <p>Choose a node in the map to see its learning objective, actual prerequisites and what it helps unlock.</p>
      </aside>
    );
  }

  const stage = graph.stages.find((item) => item.kcs.includes(kc.id));
  const kcsById = new Map(graph.kcs.map((item) => [item.id, item]));
  const prerequisites = graph.edges
    .filter((edge) => edge.to === kc.id)
    .map((edge) => ({ edge, kc: kcsById.get(edge.from) }))
    .filter((item): item is { edge: (typeof graph.edges)[number]; kc: GraphKC } => Boolean(item.kc));
  const dependents = graph.edges
    .filter((edge) => edge.from === kc.id)
    .map((edge) => ({ edge, kc: kcsById.get(edge.to) }))
    .filter((item): item is { edge: (typeof graph.edges)[number]; kc: GraphKC } => Boolean(item.kc));

  return (
    <aside className="kgw-inspector" aria-label={`Details for ${kc.name}`}>
      <div className="kgw-inspector-kicker">
        <span className="micro">{stage ? `STAGE ${stage.id} / ${stage.title}` : "DSA CONCEPT"}</span>
        {kc.cross_cutting && <span className="kgw-crosscutting-label">Cross-cutting skill</span>}
      </div>
      <div className="kgw-inspector-title">
        <div>
          <span className="kgw-kc-id">{kc.id}</span>
          <h2>{kc.name}</h2>
          <p className="kgw-inspector-area">{kc.area}</p>
        </div>
      </div>

      <section className="kgw-inspector-section">
        <span className="kgw-section-label">Learning objective</span>
        <p className="kgw-objective">{kc.objective}</p>
        <div className="kgw-facts">
          <span><Clock3 size={13} /> About {kc.minutes} min</span>
          <span>Difficulty {kc.difficulty} · author estimate</span>
        </div>
      </section>

      {kc.cross_cutting && (
        <div className="kgw-crosscutting-note">
          <strong>Applied across the curriculum</strong>
          <p>Use this analytical skill to reason about the cost of algorithms as you meet them. It is not a prerequisite edge and does not block access to another concept.</p>
        </div>
      )}

      <section className="kgw-inspector-section">
        <div className="kgw-section-heading">
          <span className="kgw-section-label">Prerequisites</span>
          <span className="kgw-count">{prerequisites.length}</span>
        </div>
        {prerequisites.length === 0 ? (
          <p className="kgw-empty-relation">No direct prerequisite links in the current curriculum model.</p>
        ) : (
          <ul className="kgw-relation-list">
            {prerequisites.map(({ edge, kc: prerequisite }) => (
              <li key={`${edge.from}-${edge.to}`}>
                <button type="button" onClick={() => onOpenConcept(prerequisite.id)}>
                  <span className="kgw-relation-name">{prerequisite.name}</span>
                  <span className={`kgw-edge-kind ${edge.type}`}>
                    {edge.type === "hard" ? "Required" : "Helpful"}
                  </span>
                  <ArrowUpRight size={14} />
                </button>
                <p>{edge.rationale}</p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="kgw-inspector-section">
        <div className="kgw-section-heading">
          <span className="kgw-section-label">Builds toward</span>
          <span className="kgw-count">{dependents.length}</span>
        </div>
        {dependents.length === 0 ? (
          <p className="kgw-empty-relation">No direct dependent concepts are listed.</p>
        ) : (
          <ul className="kgw-relation-list">
            {dependents.map(({ edge, kc: dependent }) => (
              <li key={`${edge.from}-${edge.to}`}>
                <button type="button" onClick={() => onOpenConcept(dependent.id)}>
                  <span className="kgw-relation-name">{dependent.name}</span>
                  <span className={`kgw-edge-kind ${edge.type}`}>
                    {edge.type === "hard" ? "Requires this" : "Helpful"}
                  </span>
                  <ArrowUpRight size={14} />
                </button>
                <p>{edge.rationale}</p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="kgw-inspector-actions">
        <button type="button" className="kgw-open-concept" onClick={() => onOpenConcept(kc.id)}>
          <BookOpen size={15} /> View concept
        </button>
        <button type="button" className="kgw-investigate" onClick={() => onInvestigate(kc.id)}>
          <Search size={15} /> Investigate learning gap
        </button>
      </div>

      <p className="kgw-evidence-note">
        Mastery is not inferred from this map. Learner evidence will be shown when concept-level lesson and assessment coverage is complete.
      </p>
    </aside>
  );
}

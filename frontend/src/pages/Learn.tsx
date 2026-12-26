import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, BookOpen, Clock3, ListChecks } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import AppShell from "../components/layout/AppShell";
import { LessonActivity, LessonCompletionControl } from "../components/learn/LessonActivity";
import ConceptVisualizer from "../components/learn/ConceptVisualizer";
import StatusPanel from "../components/ui/StatusPanel";
import { fetchKnowledgeGraph } from "../lib/diagnosis";
import { fetchLesson } from "../lib/lessons";
import { api, ApiError, errorMessage, isAbortError } from "../services/api";
import type {
  GraphKC,
  KnowledgeGraph as KnowledgeGraphData,
  LessonAvailability,
  LessonSection,
  OnboardingState,
} from "../types";
import "./Learn.css";

const FUNDAMENTALS_EXCLUDED = new Set(["DP", "DIJK"]);

type LessonNavigationItem = { id: string; name: string; area: string };

function relationshipLabel(type: "hard" | "soft", direction: "prerequisite" | "dependent"): string {
  if (direction === "prerequisite") {
    return type === "hard" ? "Required background" : "Helpful background";
  }
  return type === "hard" ? "Required by" : "Helpful for";
}

function ArrayMemoryExplorer() {
  const values = [12, 7, 24, 9, 18];
  const [indexInput, setIndexInput] = useState("2");
  const [selectedIndex, setSelectedIndex] = useState<number | null>(2);
  const parsedIndex = indexInput.trim() === "" ? Number.NaN : Number(indexInput);
  const validIndex = Number.isInteger(parsedIndex) && parsedIndex >= 0 && parsedIndex < values.length;

  return (
    <div className="array-memory-explorer" aria-labelledby="array-memory-title">
      <div className="array-memory-heading">
        <div>
          <span className="lesson-section-kicker">INTERACTIVE MODEL</span>
          <h3 id="array-memory-title">Explore array indexing</h3>
          <p>Select a cell or enter an index. The highlighted cell represents the value a valid lookup returns.</p>
        </div>
        <span className="array-memory-length">LENGTH = {values.length}</span>
      </div>
      <div className="array-memory-cells" role="group" aria-label="Array cells; select an index">
        {values.map((value, index) => (
          <button type="button" key={index} className={`array-memory-cell${selectedIndex === index ? " is-selected" : ""}`}
            aria-pressed={selectedIndex === index} onClick={() => { setIndexInput(String(index)); setSelectedIndex(index); }}>
            <span>{index}</span><strong>{value}</strong>
          </button>
        ))}
      </div>
      <div className="array-memory-controls">
        <label htmlFor="array-memory-index">Try an index</label>
        <input id="array-memory-index" type="number" step="1" value={indexInput}
          onChange={(event) => { setIndexInput(event.target.value); const next = Number(event.target.value); setSelectedIndex(event.target.value.trim() !== "" && Number.isInteger(next) && next >= 0 && next < values.length ? next : null); }} />
        <span className={`array-memory-result${validIndex ? " is-valid" : " is-invalid"}`} role="status" aria-live="polite">
          {validIndex ? `Valid access · arr[${parsedIndex}] = ${values[parsedIndex]}` : `Out of bounds · valid indices are 0 through ${values.length - 1}`}
        </span>
      </div>
      <p className="array-memory-footnote">This is an abstract fixed-size array model for learning index bounds. Real language implementations can differ; for example, JavaScript arrays are dynamically resizable.</p>
    </div>
  );
}

function SectionContent({ section, kcId }: { section: LessonSection; kcId: string }) {
  switch (section.type) {
    case "explanation":
      return (
        <section className="lesson-section" id={section.id} aria-labelledby={`${section.id}-heading`}>
          <h2 id={`${section.id}-heading`}>{section.heading}</h2>
          <div className="lesson-prose">
            {section.paragraphs.map((paragraph, index) => <p key={`${section.id}-p-${index}`}>{paragraph}</p>)}
          </div>
          {section.key_points.length > 0 && (
            <ul className="lesson-key-points">
              {section.key_points.map((point, index) => <li key={`${section.id}-point-${index}`}>{point}</li>)}
            </ul>
          )}
        </section>
      );

    case "worked_example":
      return (
        <section className="lesson-section" id={section.id} aria-labelledby={`${section.id}-heading`}>
          <div className="lesson-section-kicker">WORKED EXAMPLE</div>
          <h2 id={`${section.id}-heading`}>{section.heading}</h2>
          <p className="lesson-example-scenario">{section.scenario}</p>
          <ol className="lesson-example-steps">
            {section.steps.map((step, index) => (
              <li key={`${section.id}-step-${index}`}>
                <span className="lesson-step-number">{String(index + 1).padStart(2, "0")}</span>
                <div>
                  <h3>{step.title}</h3>
                  <p>{step.explanation}</p>
                  {step.code && <pre className="lesson-code"><code>{step.code}</code></pre>}
                </div>
              </li>
            ))}
          </ol>
          <p className="lesson-example-takeaway"><strong>Takeaway</strong>{section.takeaway}</p>
        </section>
      );

    case "misconception":
      return (
        <section className="lesson-section lesson-misconception" id={section.id} aria-labelledby={`${section.id}-heading`}>
          <div className="lesson-section-kicker">COMMON MISCONCEPTION</div>
          <h2 id={`${section.id}-heading`}>{section.heading}</h2>
          <div className="lesson-misconception-grid">
            <div>
              <span>THE MISCONCEPTION</span>
              <p>{section.misconception}</p>
            </div>
            <div>
              <span>THE CORRECTION</span>
              <p>{section.correction}</p>
            </div>
          </div>
          <p className="lesson-why-it-matters">{section.why_it_matters}</p>
        </section>
      );

    case "callout":
      return (
        <aside className={`lesson-callout lesson-callout--${section.tone}`} id={section.id} aria-label={`${section.tone}: ${section.heading}`}>
          <div className="lesson-section-kicker">{section.tone === "warning" ? "WATCH FOR THIS" : section.tone === "tip" ? "USEFUL TIP" : "NOTE"}</div>
          <h2>{section.heading}</h2>
          <p>{section.body}</p>
        </aside>
      );

    case "guided_activity":
      return <LessonActivity kcId={kcId} section={section} />;

    case "visualization_brief":
      return (
        <section className="lesson-section lesson-visualization" id={section.id} aria-labelledby={`${section.id}-heading`}>
          <div className="lesson-section-kicker">VISUAL WALKTHROUGH</div>
          <h2 id={`${section.id}-heading`}>{section.heading}</h2>
          <p className="lesson-visual-purpose">{section.purpose}</p>
          {kcId === "ARR" && section.visualization === "array_trace" ? <ArrayMemoryExplorer /> : <ConceptVisualizer kcId={kcId} section={section} />}
          <ol className="lesson-visual-steps">
            {section.steps.map((step, index) => (
              <li key={`${section.id}-visual-${index}`}>
                <span className="lesson-step-number">{String(index + 1).padStart(2, "0")}</span>
                <div>
                  <h3>{step.title}</h3>
                  <p>{step.explanation}</p>
                  {step.focus.length > 0 && (
                    <div className="lesson-focus-items" aria-label="Items in focus">
                      {step.focus.map((item, focusIndex) => <span key={`${section.id}-focus-${focusIndex}`}>{item}</span>)}
                    </div>
                  )}
                </div>
              </li>
            ))}
          </ol>
        </section>
      );
  }
  return null;
}

export default function Learn() {
  const { conceptId } = useParams();
  const isLibrary = conceptId === undefined;

  const [graph, setGraph] = useState<KnowledgeGraphData | null>(null);
  const [preferences, setPreferences] = useState<OnboardingState["preferences"]>(null);
  const [availability, setAvailability] = useState<LessonAvailability | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lessonError, setLessonError] = useState<string | null>(null);
  const [trackRestricted, setTrackRestricted] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [generationError, setGenerationError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const load = useCallback(async () => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    setError(null);
    setLessonError(null);
    setTrackRestricted(false);
    setGenerationError(null);
    setAvailability(null);

    try {
      const [graphData, onboarding] = await Promise.all([
        fetchKnowledgeGraph(controller.signal),
        api.get<OnboardingState>("/api/onboarding", { signal: controller.signal }),
      ]);
      if (controller.signal.aborted) return;
      setGraph(graphData);
      setPreferences(onboarding.preferences);

      if (conceptId && graphData.kcs.some((kc) => kc.id === conceptId)) {
        try {
          const lessonData = await fetchLesson(conceptId, controller.signal);
          if (!controller.signal.aborted) setAvailability(lessonData);
        } catch (lessonLoadError) {
          if (isAbortError(lessonLoadError) || controller.signal.aborted) return;
          setLessonError(errorMessage(lessonLoadError));
          setTrackRestricted(lessonLoadError instanceof ApiError && lessonLoadError.status === 403);
        }
      }
    } catch (loadError) {
      if (isAbortError(loadError) || controller.signal.aborted) return;
      setGraph(null);
      setError(errorMessage(loadError));
    } finally {
      if (abortRef.current === controller) setLoading(false);
    }
  }, [conceptId]);

  useEffect(() => {
    void load();
    return () => abortRef.current?.abort();
  }, [load]);

  const kcsById = useMemo(() => {
    const map = new Map<string, GraphKC>();
    for (const kc of graph?.kcs ?? []) map.set(kc.id, kc);
    return map;
  }, [graph]);

  const availableKcIds = useMemo(() => {
    if (!graph) return new Set<string>();
    if (preferences?.desired_depth !== "fundamentals") return new Set(graph.kcs.map((kc) => kc.id));
    return new Set(graph.kcs.map((kc) => kc.id).filter((id) => !FUNDAMENTALS_EXCLUDED.has(id)));
  }, [graph, preferences]);

  const orderedConcepts = useMemo<LessonNavigationItem[]>(() => {
    if (!graph) return [];
    return graph.stages
      .flatMap((stage) => stage.kcs)
      .filter((id) => availableKcIds.has(id))
      .map((id) => kcsById.get(id))
      .filter((kc): kc is GraphKC => kc !== undefined)
      .map((kc) => ({ id: kc.id, name: kc.name, area: kc.area }));
  }, [graph, availableKcIds, kcsById]);

  const concept = conceptId ? (kcsById.get(conceptId) ?? null) : null;
  const conceptFound = !isLibrary && graph !== null && concept !== null;
  const conceptIndex = orderedConcepts.findIndex((item) => item.id === conceptId);
  const previousConcept = conceptIndex > 0 ? orderedConcepts[conceptIndex - 1] : null;
  const nextConcept = conceptIndex >= 0 && conceptIndex < orderedConcepts.length - 1
    ? orderedConcepts[conceptIndex + 1]
    : null;

  const prerequisites = useMemo(
    () => concept && graph
      ? graph.edges
          .filter((edge) => edge.to === concept.id && availableKcIds.has(edge.from))
          .map((edge) => ({ edge, kc: kcsById.get(edge.from) }))
          .filter((item): item is { edge: (typeof graph.edges)[number]; kc: GraphKC } => item.kc !== undefined)
      : [],
    [concept, graph, kcsById, availableKcIds],
  );

  const dependents = useMemo(
    () => concept && graph
      ? graph.edges
          .filter((edge) => edge.from === concept.id && availableKcIds.has(edge.to))
          .map((edge) => ({ edge, kc: kcsById.get(edge.to) }))
          .filter((item): item is { edge: (typeof graph.edges)[number]; kc: GraphKC } => item.kc !== undefined)
      : [],
    [concept, graph, kcsById, availableKcIds],
  );

  const pageTitle = isLibrary ? "Concept library" : conceptFound ? concept.name : "Learning session";
  const lessonContent = availability?.lesson ?? null;
  const isGeneratedLesson = availability?.status === "generated";

  const generateLesson = async (forceRegenerate = false) => {
    if (!conceptId || generating) return;
    setGenerating(true);
    setGenerationError(null);
    try {
      const generated = await api.post<LessonAvailability>(`/api/lessons/${encodeURIComponent(conceptId)}/generate`, { force_regenerate: forceRegenerate });
      setAvailability(generated);
    } catch (generationFailure) {
      setGenerationError(errorMessage(generationFailure));
    } finally {
      setGenerating(false);
    }
  };

  const renderLibrary = () => (
    <div className="learn-library-page">
      <div className="learn-library-intro">
        <p>Explore the concepts in your selected DSA curriculum. Work through the stages in order as a suggested route; use the knowledge graph to understand dependencies and revisit topics you already know.</p>
        {preferences?.desired_depth === "fundamentals" && (
          <span className="learn-track-note">Fundamentals · 8 concepts</span>
        )}
      </div>
      {graph?.stages.map((stage) => {
        const stageConcepts = stage.kcs
          .filter((id) => availableKcIds.has(id))
          .map((id) => kcsById.get(id))
          .filter((kc): kc is GraphKC => kc !== undefined);
        if (stageConcepts.length === 0) return null;
        return (
          <section className="learn-library-stage" key={stage.id}>
            <div className="learn-library-stage-heading">
              <span>STAGE {String(stage.id).padStart(2, "0")}</span>
              <div>
                <h2>{stage.title}</h2>
                <p>{stage.description}</p>
              </div>
            </div>
            <ul className="learn-library-list">
              {stageConcepts.map((kc) => (
                <li key={kc.id}>
                  <Link to={`/learn/${encodeURIComponent(kc.id)}`} className="learn-library-row">
                    <span className="learn-library-code">{kc.id}</span>
                    <span className="learn-library-copy">
                      <strong>{kc.name}{stage.id === 1 && stageConcepts[0]?.id === kc.id && <em className="learn-start-label">Suggested starting point</em>}</strong>
                      <span>{kc.objective}</span>
                    </span>
                    <span className="learn-library-time">{kc.minutes} min est.</span>
                    <ArrowRight size={16} aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
      {preferences?.desired_depth === "fundamentals" && (
        <p className="learn-library-footnote">Dynamic Programming and Dijkstra's Algorithm are part of the Interview-ready curriculum.</p>
      )}
    </div>
  );

  const renderRelationships = () => (
    <details className="lesson-context-disclosure">
      <summary>Learning context <span>Prerequisites and what builds next</span></summary>
      <section className="lesson-context-block" aria-labelledby="lesson-context-heading">
        <h2 id="lesson-context-heading">Learning context</h2>
      {prerequisites.length > 0 ? (
        <div className="lesson-context-group">
          <h3>Background to review</h3>
          <ul>
            {prerequisites.map(({ edge, kc }) => (
              <li key={`${edge.from}-${edge.to}`}>
                <Link to={`/learn/${encodeURIComponent(kc.id)}`}>{kc.name}</Link>
                <span>{relationshipLabel(edge.type, "prerequisite")}</span>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <p className="lesson-context-empty">No earlier concepts are listed as direct prerequisites in this curriculum.</p>
      )}
      {dependents.length > 0 && (
        <div className="lesson-context-group">
          <h3>What builds on this</h3>
          <ul>
            {dependents.map(({ edge, kc }) => (
              <li key={`${edge.from}-${edge.to}`}>
                <Link to={`/learn/${encodeURIComponent(kc.id)}`}>{kc.name}</Link>
                <span>{relationshipLabel(edge.type, "dependent")}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      </section>
    </details>
  );

  const renderConcept = () => {
    if (!concept) {
      return (
        <StatusPanel
          variant="empty"
          title="Concept not found"
          message="This concept is not part of the current DSA curriculum. Return to the concept map or browse the available library."
          action={<Link to="/knowledge-graph" className="primary-btn">Back to concept map</Link>}
        />
      );
    }

    return (
      <div className="lesson-page">
        <nav className="learn-actions" aria-label="Lesson navigation">
          <Link to="/knowledge-graph" className="learn-back-link"><ArrowLeft size={15} /> Concept map</Link>
          <Link to="/learn" className="learn-secondary-link">Concept library</Link>
        </nav>

        {trackRestricted && (
          <StatusPanel
            variant="error"
            title="This topic is outside your learning track"
            message="Dynamic Programming and Dijkstra's Algorithm are available in the Interview-ready track. You can change your curriculum scope in Preferences."
            action={<Link to="/onboarding" className="primary-btn">Open preferences</Link>}
          />
        )}

        {!trackRestricted && lessonError && (
          <StatusPanel
            variant="error"
            title="Could not load this lesson"
            message={lessonError}
            action={<button className="primary-btn" onClick={() => void load()}>Try again</button>}
          />
        )}

        {!lessonError && !trackRestricted && availability?.status === "unpublished" && (
          <div className="lesson-unpublished" role="status">
            <span className="lesson-section-kicker">TEMPORARY LEARNING CONTENT</span>
            <h2>No reviewed lesson is available yet</h2>
            <p>{availability.message ?? "You can generate a temporary AI lesson for this concept. It will be labelled as unreviewed and will not count as peer-reviewed content."}</p>
            <button className="primary-btn" type="button" onClick={() => void generateLesson()} disabled={generating}>
              {generating ? "Generating lesson…" : "Generate temporary lesson"}
            </button>
            {generationError && <p className="lesson-generation-error" role="alert">{generationError}</p>}
          </div>
        )}

        {!lessonError && !trackRestricted && lessonContent && (
          <div className="lesson-layout">
            <article className="lesson-article">
              {isGeneratedLesson && (
                <section className="lesson-personalization-actions" aria-label="Personalized lesson controls">
                  <p>Personalization uses saved study preferences and available learning evidence. With no evidence, Akademos starts from a beginner-friendly baseline. Refresh after changing preferences or completing more practice.</p>
                  <button className="secondary-btn" type="button" onClick={() => void generateLesson(true)} disabled={generating}>
                    {generating ? "Refreshing lesson…" : "Refresh personalized lesson"}
                  </button>
                  {generationError && <p className="lesson-generation-error" role="alert">{generationError}</p>}
                </section>
              )}
              <header className="lesson-intro">
                <div className="lesson-intro-topline">
                  <span>{concept.area}</span>
                  <span>{concept.cross_cutting ? "CROSS-CUTTING CONCEPT" : "DSA CURRICULUM"}</span>
                </div>
                <p className="lesson-summary">{lessonContent.summary}</p>
                <dl className="lesson-meta">
                  <div>
                    <dt><Clock3 size={14} /> Estimated study time</dt>
                    <dd>{lessonContent.estimated_minutes} min</dd>
                  </div>
                  <div>
                    <dt><BookOpen size={14} /> Content status</dt>
                    <dd>{isGeneratedLesson ? "AI-generated · Not peer-reviewed" : "Peer reviewed"}</dd>
                  </div>
                </dl>
              </header>

              <section className="lesson-objectives" aria-labelledby="lesson-objectives-heading">
                <div className="lesson-section-kicker">AFTER THIS LESSON</div>
                <h2 id="lesson-objectives-heading">What you will be able to do</h2>
                <ul>
                  {lessonContent.learning_objectives.map((objective, index) => (
                    <li key={`objective-${index}`}><ListChecks size={15} aria-hidden="true" />{objective}</li>
                  ))}
                </ul>
              </section>

              <div className="lesson-sections">
                {lessonContent.sections.map((section) => <SectionContent key={section.id} section={section} kcId={lessonContent.kc_id} />)}
              </div>
              <LessonCompletionControl kcId={lessonContent.kc_id} />

              {lessonContent.references.length > 0 && (
                <section className="lesson-references" aria-labelledby="lesson-references-heading">
                  <div className="lesson-section-kicker">GO FURTHER</div>
                  <h2 id="lesson-references-heading">References</h2>
                  <ul>
                    {lessonContent.references.map((reference) => (
                      <li key={reference.url}>
                        <a href={reference.url} target="_blank" rel="noopener noreferrer">
                          <strong>{reference.title}</strong>
                          <span>{reference.publisher}</span>
                        </a>
                        <p>{reference.relevance}</p>
                      </li>
                    ))}
                  </ul>
                </section>
              )}

              <footer className="lesson-provenance">
                <span>{isGeneratedLesson ? "AI-generated content · Not peer-reviewed" : `Written by ${lessonContent.author}`}</span>
                {lessonContent.reviewed_by && <span>Reviewed by {lessonContent.reviewed_by}</span>}
              </footer>
            </article>

            <aside className="lesson-rail">
              <nav className="lesson-toc" aria-label="On this lesson">
                <h2>On this lesson</h2>
                <ol>
                  <li><a href="#lesson-objectives-heading">Learning objectives</a></li>
                  {lessonContent.sections.map((section) => (
                    <li key={section.id}><a href={`#${section.id}`}>{section.heading}</a></li>
                  ))}
                  {lessonContent.references.length > 0 && <li><a href="#lesson-references-heading">References</a></li>}
                </ol>
              </nav>
              {renderRelationships()}
            </aside>
          </div>
        )}

        {!lessonError && !trackRestricted && !lessonContent && (
          <section className="lesson-overview-fallback">
            <div className="lesson-section-kicker">{concept.area}</div>
            <h2>About this concept</h2>
            <p>{concept.objective}</p>
            {renderRelationships()}
          </section>
        )}

        {!trackRestricted && !lessonError && (
          <nav className="lesson-neighbors" aria-label="Previous and next concepts">
            <div>
              {previousConcept ? (
                <Link to={`/learn/${encodeURIComponent(previousConcept.id)}`}>
                  <span><ArrowLeft size={14} /> PREVIOUS CONCEPT</span>
                  <strong>{previousConcept.name}</strong>
                </Link>
              ) : <span className="lesson-neighbor-empty">Beginning of your selected curriculum</span>}
            </div>
            <div className="lesson-neighbor-next">
              {nextConcept ? (
                <Link to={`/learn/${encodeURIComponent(nextConcept.id)}`}>
                  <span>NEXT CONCEPT <ArrowRight size={14} /></span>
                  <strong>{nextConcept.name}</strong>
                </Link>
              ) : <span className="lesson-neighbor-empty">End of your selected curriculum</span>}
            </div>
          </nav>
        )}
      </div>
    );
  };

  return (
    <AppShell title={pageTitle} eyebrow={isLibrary ? "LEARN" : "LESSON"}>
      {loading && (
        <StatusPanel
          variant="loading"
          title={isLibrary ? "Loading your concept library…" : "Preparing your lesson…"}
          message="Curriculum and lesson content are loaded from the authenticated Akademos API."
        />
      )}

      {!loading && error && (
        <StatusPanel
          variant="error"
          title="Could not load your learning workspace"
          message={error}
          action={<button className="primary-btn" onClick={() => void load()}>Try again</button>}
        />
      )}

      {!loading && !error && graph && (isLibrary ? renderLibrary() : renderConcept())}
    </AppShell>
  );
}

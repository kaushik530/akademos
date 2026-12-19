export type MasteryStatus = 'mastered' | 'learning' | 'weak' | 'locked';
export type Concept = { id:string; name:string; mastery:number; status:MasteryStatus; difficulty:number; x:number; y:number; prerequisites?:string[] };
export type RoadmapItem = { id:string; title:string; meta:string; mastery:number; status:'done'|'current'|'upcoming'; time:string; description:string };

/* ------------------------------ */
/* Authentication API contracts   */
/* ------------------------------ */

export type AuthUser = {
  id: number;
  name: string;
  email: string;
  created_at: string;
};

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: AuthUser;
};

/* ------------------------------ */
/* Assessment API contracts       */
/* ------------------------------ */

export type QuestionOption = {
  id: string;
  text: string;
};

export type AssessmentQuestion = {
  id: string;
  primary_kc: string;
  tagged_kcs: string[];
  kind: 'diagnostic' | 'guided' | 'reassess' | string;
  format: 'mcq' | 'typed' | string;
  stem: string;
  options: QuestionOption[] | null;
};

export type AssessmentQuestionResponse = {
  done: boolean;
  question: AssessmentQuestion | null;
};

export type SubmitAssessmentResponse = {
  question_id: string;
  correct: boolean;
  explanation: string;
  label: string;
  next: 'question' | 'done';
};

/* ------------------------------ */
/* Onboarding API contracts       */
/* ------------------------------ */

export type Subject = 'dsa';
export type DesiredDepth = 'fundamentals' | 'interview_ready' | 'advanced';
export type Weekday =
  | 'monday'
  | 'tuesday'
  | 'wednesday'
  | 'thursday'
  | 'friday'
  | 'saturday'
  | 'sunday';

export type OnboardingPreferences = {
  id: number;
  subject: Subject;
  desired_depth: DesiredDepth;
  daily_study_minutes: number;
  available_days: Weekday[];
  target_date: string | null;
  created_at: string;
  updated_at: string;
};

export type OnboardingPayload = {
  desired_depth: 'fundamentals' | 'interview_ready';
  daily_study_minutes: number;
  available_days: Weekday[];
  target_date: string | null;
};

export type OnboardingState = {
  completed: boolean;
  preferences: OnboardingPreferences | null;
};

/* ------------------------------ */
/* Curriculum API contracts       */
/* ------------------------------ */

export type CurriculumScope = 'fundamentals' | 'interview_ready';
export type PrerequisiteEdgeType = 'hard' | 'soft';
export type CurriculumMasteryStatus =
  | 'not_started'
  | 'learning'
  | 'weak'
  | 'mastered'
  | string;
export type CurriculumMasteryLabel =
  | 'no_evidence'
  | 'needs_practice'
  | 'unclear'
  | 'looks_solid'
  | string;

export type ProficiencyLevel = {
  level: number;
  key: string;
  name: string;
  description: string;
};

export type ScopeInfo = {
  key: CurriculumScope;
  name: string;
  audience: string;
  description: string;
  concept_count: number;
};

export type ModuleSummary = {
  key: string;
  name: string;
  description: string;
  order_index: number;
  topic_count: number;
  subtopic_count: number;
  concept_count: number;
  fundamentals_concept_count: number;
  interview_ready_concept_count: number;
  estimated_minutes: number;
  scopes: CurriculumScope[];
};

export type CurriculumOverview = {
  curriculum_key: string;
  version: string;
  title: string;
  description: string;
  scope: CurriculumScope | null;
  module_count: number;
  topic_count: number;
  subtopic_count: number;
  concept_count: number;
  edge_count: number;
  scopes: ScopeInfo[];
  proficiency_levels: ProficiencyLevel[];
  modules: ModuleSummary[];
};

export type ModuleListResponse = {
  curriculum_key: string;
  version: string;
  scope: CurriculumScope | null;
  module_count: number;
  concept_count: number;
  modules: ModuleSummary[];
};

export type ConceptPrerequisite = {
  prerequisite_key: string;
  name: string;
  edge_type: PrerequisiteEdgeType;
  rationale: string;
  module_key: string;
  module_name: string;
  order_index: number;
};

export type ConceptDependent = {
  concept_key: string;
  name: string;
  edge_type: PrerequisiteEdgeType;
  rationale: string;
  module_key: string;
  module_name: string;
  order_index: number;
};

export type ConceptCatalogItem = {
  key: string;
  name: string;
  description: string;
  objectives: string[];
  domain: string;
  difficulty: number;
  estimated_minutes: number;
  fundamentals_depth: number | null;
  interview_ready_depth: number | null;
  fundamentals_target_label: string | null;
  interview_ready_target_label: string | null;
  scopes: CurriculumScope[];
  module_key: string;
  topic_key: string;
  subtopic_key: string;
  order_index: number;
  prerequisites: ConceptPrerequisite[];
};

export type SubtopicCatalog = {
  key: string;
  name: string;
  description: string;
  order_index: number;
  concepts: ConceptCatalogItem[];
};

export type TopicCatalog = {
  key: string;
  name: string;
  description: string;
  order_index: number;
  subtopics: SubtopicCatalog[];
};

export type ModuleDetail = {
  key: string;
  name: string;
  description: string;
  order_index: number;
  domain: string;
  topic_count: number;
  subtopic_count: number;
  concept_count: number;
  estimated_minutes: number;
  scopes: CurriculumScope[];
  topics: TopicCatalog[];
};

export type ConceptDetail = {
  key: string;
  name: string;
  description: string;
  objectives: string[];
  domain: string;
  difficulty: number;
  estimated_minutes: number;
  fundamentals_depth: number | null;
  interview_ready_depth: number | null;
  fundamentals_target_label: string | null;
  interview_ready_target_label: string | null;
  scopes: CurriculumScope[];
  module_key: string;
  module_name: string;
  topic_key: string;
  topic_name: string;
  subtopic_key: string;
  subtopic_name: string;
  order_index: number;
  prerequisites: ConceptPrerequisite[];
  dependents: ConceptDependent[];
};

export type GraphNode = {
  key: string;
  name: string;
  description: string;
  module_key: string;
  module_name: string;
  topic_key: string;
  subtopic_key: string;
  difficulty: number;
  estimated_minutes: number;
  scopes: CurriculumScope[];
  fundamentals_depth: number | null;
  interview_ready_depth: number | null;
  order_index: number;
};

export type GraphEdge = {
  from_key: string;
  to_key: string;
  edge_type: PrerequisiteEdgeType;
  rationale: string;
};

export type CurriculumGraph = {
  curriculum_key: string;
  version: string;
  scope: CurriculumScope | null;
  node_count: number;
  edge_count: number;
  nodes: GraphNode[];
  edges: GraphEdge[];
};

export type ProgressSummary = {
  total_concepts: number;
  mastered_count: number;
  learning_count: number;
  weak_count: number;
  not_started_count: number;
  locked_count: number;
  started_count: number;
  eligible_count: number;
};

export type ProgressPrerequisite = {
  prerequisite_key: string;
  name: string;
  module_key: string;
  edge_type: PrerequisiteEdgeType;
  rationale: string;
  mastered: boolean;
};

export type ConceptProgress = {
  key: string;
  name: string;
  description: string;
  objectives: string[];
  domain: string;
  difficulty: number;
  estimated_minutes: number;
  fundamentals_depth: number | null;
  interview_ready_depth: number | null;
  scopes: CurriculumScope[];
  target_depth: number;
  target_depth_label: string;
  module_key: string;
  topic_key: string;
  subtopic_key: string;
  order_index: number;
  mastery_label: CurriculumMasteryLabel;
  mastery_status: CurriculumMasteryStatus;
  evidence_count: number;
  correct_answers: number;
  wrong_answers: number;
  prerequisites: ProgressPrerequisite[];
  hard_prerequisites_met: boolean;
  soft_prerequisites_met: boolean;
  locked: boolean;
  eligible: boolean;
  is_next: boolean;
};

export type NextConcept = ConceptProgress & {
  module_name: string;
  reason: string;
  reason_label: string;
  unlocks_count: number;
};

export type SubtopicProgress = {
  key: string;
  name: string;
  description: string;
  order_index: number;
  concepts: ConceptProgress[];
};

export type TopicProgress = {
  key: string;
  name: string;
  description: string;
  order_index: number;
  subtopics: SubtopicProgress[];
};

export type ModuleProgress = {
  key: string;
  name: string;
  description: string;
  order_index: number;
  summary: ProgressSummary;
  status: string;
  has_next: boolean;
  topics: TopicProgress[];
};

export type WeakConcept = {
  key: string;
  name: string;
  module_key: string;
  target_depth: number;
  target_depth_label: string;
  mastery_label: CurriculumMasteryLabel;
  evidence_count: number;
};

export type CurriculumProgress = {
  curriculum_key: string;
  curriculum_version: string;
  scope: CurriculumScope;
  scope_source: string;
  summary: ProgressSummary;
  modules: ModuleProgress[];
  next_concept: NextConcept | null;
  weak_concepts: WeakConcept[];
};

/* ------------------------------ */
/* Knowledge graph API contracts  */
/* ------------------------------ */

export type GraphKC = {
  id: string;
  name: string;
  area: string;
  difficulty: number;
  difficulty_basis: string;
  minutes: number;
  objective: string;
  cross_cutting: boolean;
};

export type GraphStage = {
  id: number;
  title: string;
  description: string;
  kcs: string[];
};

export type GraphEdge = {
  from: string;
  to: string;
  type: 'hard' | 'soft';
  rationale: string;
  source: string;
  review: string;
};

export type KnowledgeGraph = {
  kcs: GraphKC[];
  stages: GraphStage[];
  edges: GraphEdge[];
};

/* ------------------------------ */
/* Diagnosis API contracts        */
/* ------------------------------ */

export type DiagnosisOutcome =
  | 'no_struggle'
  | 'insufficient_evidence'
  | 'root_gap_confirmed'
  | 'suspected_root'
  | 'target_itself';

export type FindingState = 'suspected' | 'confirmed' | 'rejected' | 'inconclusive';

export type DiagnosisFinding = {
  kc_id: string;
  state: FindingState;
  distance: number;
  is_soft_path: boolean;
  path: string[];
  reasons: string[];
  total_answers: number;
  correct_answers: number;
  wrong_answers: number;
};

export type TargetEvidence = {
  label: string;
  total_answers: number;
  correct_answers: number;
  wrong_answers: number;
};

export type DiagnosisResponse = {
  target_kc: string;
  outcome: DiagnosisOutcome;
  primary_root_kc: string | null;
  target_evidence: TargetEvidence | null;
  findings: DiagnosisFinding[];
  recommended_probes: AssessmentQuestion[];
  further_investigation_possible: boolean;
  reasons: string[];
};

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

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

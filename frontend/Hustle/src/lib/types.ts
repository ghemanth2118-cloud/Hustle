/** Shared types derived strictly from docs/05-api-contract.md */

export type DocumentStatus =
  | 'uploaded'
  | 'extracting'
  | 'questions_pending'
  | 'ready'
  | 'failed';

export type MasteryStatus = 'untested' | 'red' | 'yellow' | 'green';

export type MistakeType = 'conceptual' | 'calculation' | 'careless' | 'misread';

export type ApiErrorCode =
  | 'INVALID_FILE'
  | 'NOT_FOUND'
  | 'NOT_READY'
  | 'VALIDATION_ERROR'
  | 'RATE_LIMITED'
  | 'INTERNAL_ERROR'
  | 'NETWORK_ERROR'
  | (string & {});

export interface ApiErrorBody {
  error: {
    code: ApiErrorCode;
    message: string;
  };
}

export interface HealthResponse {
  status: string;
}

export interface UploadResponse {
  document_id: number;
  status: DocumentStatus;
}

export interface DemoLoadResponse {
  document_id: number;
  status: DocumentStatus;
}

export interface DocumentItem {
  id: number;
  title: string;
  subject: string | null;
  status: DocumentStatus;
  concept_count: number;
  created_at: string;
}

export interface DocumentsResponse {
  documents: DocumentItem[];
}

export type ProcessingStep =
  | 'Reading PDF'
  | 'Finding concepts'
  | 'Mapping prerequisites'
  | 'Preparing questions'
  | 'Ready'
  | (string & {});

export interface DocumentStatusResponse {
  document_id: number;
  status: DocumentStatus;
  step: ProcessingStep;
  progress: number;
  error_message: string | null;
}

export type LearningStatus = 'not_started' | 'in_progress' | 'completed' | 'needs_revision';

export interface GraphNode {
  id: number;
  name: string;
  description: string;
  mastery: number;
  status: MasteryStatus;
  attempts: number;
  prerequisite_ids: number[];
  unit_name?: string | null;
  source_page?: number | null;
  completed?: boolean;
  learning_status?: LearningStatus;
  accuracy?: number | null;
}

export interface ConceptGuideRelated {
  id: number;
  name: string;
  status: MasteryStatus;
}

export interface ConceptGuideData {
  introduction: string;
  detailed_explanation: string;
  importance: string;
  prerequisites_summary: string[];
  step_by_step: string[];
  formulas: { formula: string; meaning: string }[];
  real_world_applications: string[];
  practical_examples: string[];
  solved_examples: { problem: string; solution: string }[];
  common_mistakes: string[];
  confused_concepts: { concept: string; distinction: string }[];
  key_points: string[];
  related_concepts: string[];
  practice_questions: string[];
  revision_notes: string[];
  source_excerpts?: string[];
  source_vs_ai_note?: string;
}

export interface ConceptGuideResponse {
  concept_id: number;
  document_id: number;
  name: string;
  description: string;
  unit_name?: string | null;
  source_page?: number | null;
  mastery: number;
  status: MasteryStatus;
  learning_status: LearningStatus;
  completed: boolean;
  attempts: number;
  accuracy?: number | null;
  prerequisites: ConceptGuideRelated[];
  downstream: ConceptGuideRelated[];
  guide: ConceptGuideData;
}

export interface ConceptCompleteResponse {
  concept_id: number;
  completed: boolean;
  learning_status: LearningStatus;
}

export interface GraphEdge {
  from: number;
  to: number;
}

export interface DocumentGraphResponse {
  document_id: number;
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export type QuizMode = 'topic' | 'unit' | 'full' | 'random' | 'weak' | 'exam' | 'timed';
export type DifficultyLevel = 'beginner' | 'easy' | 'intermediate' | 'advanced' | 'expert';

export interface QuizQuestion {
  id: number;
  concept_id: number;
  concept_name: string;
  text: string;
  options: string[];
  difficulty: number;
  difficulty_label?: string;
  question_type?: string;
  unit_name?: string | null;
  source_page?: number | null;
  matching_prompts?: string[] | null;
  matching_choices?: string[] | null;
}

export interface QuizProgress {
  answered: number;
  total: number;
}

export interface QuizStartRequest {
  document_id: number;
  concept_id: number | null;
  total_questions?: number;
  mode?: QuizMode;
  unit_name?: string | null;
  difficulty_filter?: DifficultyLevel | null;
  time_limit_seconds?: number | null;
}

export interface QuizStartResponse {
  session_id: number;
  progress: QuizProgress;
  question: QuizQuestion;
  mode?: string;
  time_limit_seconds?: number | null;
}

export interface QuizAnswerRequest {
  session_id: number;
  question_id: number;
  chosen_idx?: number | null;
  chosen_indices?: number[] | null;
  text_answer?: string | null;
  matching_pairs?: Record<string, string> | null;
  time_taken_ms: number;
}

export interface RootCausePathNode {
  id: number;
  name: string;
}

export interface RootCauseInfo {
  concept_id: number;
  name: string;
  mastery: number;
  status: MasteryStatus;
  path: RootCausePathNode[];
}

export interface QuizAnswerResponse {
  is_correct: boolean;
  correct_idx: number;
  correct_answer_text?: string | null;
  explanation: string;
  misconception: string | null;
  mastery: {
    concept_id: number;
    before: number;
    after: number;
    status: MasteryStatus;
  };
  root_cause: RootCauseInfo | null;
  progress: QuizProgress;
  finished: boolean;
  next_question: QuizQuestion | null;
  related_concept?: RootCausePathNode | null;
  recommended_action?: string | null;
}

export interface QuizSummaryResponse {
  session_id: number;
  document_id: number;
  score: {
    correct: number;
    total: number;
  };
  concepts_tested: number;
  newly_red: { id: number; name: string; mastery: number }[];
  improved: { id: number; name: string; before: number; after: number }[];
}

export interface GapItem {
  concept_id: number;
  name: string;
  mastery: number;
  status: MasteryStatus;
  root_cause: {
    concept_id: number;
    name: string;
    mastery: number;
  } | null;
  mistake_type: MistakeType | null;
  suggested_action: string;
}

export interface GapsResponse {
  document_id: number;
  gaps: GapItem[];
}

export interface RevisionTodayItem {
  concept_id: number;
  name: string;
  mastery: number;
  status: MasteryStatus;
  due_at: string;
  reason: string;
  estimated_minutes: number;
}

export interface RevisionUpcomingItem {
  concept_id: number;
  name: string;
  due_at: string;
  status: MasteryStatus;
  estimated_minutes: number;
}

export interface RevisionResponse {
  today: RevisionTodayItem[];
  upcoming: RevisionUpcomingItem[];
}

export interface CompleteRevisionResponse {
  concept_id: number;
  next_review: string;
}

export interface UnitPerformance {
  unit_name: string;
  accuracy: number;
  attempts: number;
  mastery_avg: number;
  concepts_count: number;
}

export interface ConceptPerformance {
  concept_id: number;
  name: string;
  unit_name?: string | null;
  mastery: number;
  status: string;
  attempts: number;
  accuracy?: number | null;
  completed: boolean;
}

export interface DifficultyAccuracy {
  difficulty: string;
  attempts: number;
  correct: number;
  accuracy: number;
}

export interface DashboardResponse {
  readiness: {
    value: number;
    label: string;
  };
  counts: {
    green: number;
    yellow: number;
    red: number;
    untested: number;
  };
  streak_days: number;
  today_tasks: number;
  mastery_trend: { date: string; average: number }[];
  recent_activity: { type: string; text: string; at: string }[];
  accuracy?: number;
  total_attempts?: number;
  correct_attempts?: number;
  completion_percent?: number;
  unit_performance?: UnitPerformance[];
  concept_performance?: ConceptPerformance[];
  difficulty_accuracy?: DifficultyAccuracy[];
  strongest_concepts?: ConceptPerformance[];
  weakest_concepts?: ConceptPerformance[];
  revision_due?: ConceptPerformance[];
}

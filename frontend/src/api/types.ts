// Keep these API contracts in sync with backend/app/schemas.py and docs/API.md.

export type Translation = 'source' | 'machine' | 'reviewed'

export type ErrorResponse = {
  error: { code: string; message: string }
}

export type HealthResponse = {
  status: string
  content_version: string
  engine_version: string
  active_skills: number
  active_items: number
  generators: number
  languages: string[]
}

export type Skill = {
  id: string
  name: string
  name_lang: string
  translation: Translation
  strand: string
  nl_domain: string
  year_intro: number
  band: number
  keystone: boolean
  active: boolean
  prerequisites: string[]
}

export type SkillsResponse = {
  content_version: string
  lang: string
  skills: Skill[]
}

export type Resource = {
  skill_id: string
  title: string | null
  url: string | null
  language: string | null
  format: string | null
  level: string | null
  license: string | null
}

export type SkillResourcesResponse = {
  skill_id: string
  lang: string
  resources: Resource[]
}

export type Cohort = {
  id: string
  name: string
  join_code: string
  created_at: string
}

export type Student = {
  id: string
  cohort_id: string
  alias: string
  age_band: number
  ui_lang: string
  created_at: string
}

export type QuestionType = 'numeric' | 'multiple_choice'

export type AnswerOption = {
  id: string
  text: string
}

/**
 * Known `question.visual` payloads (backend/data/items.json). The backend
 * declares `visual` as `dict[str, Any]`, so `Question.visual` stays untyped
 * and is narrowed at runtime by `parseVisual` (lib/visual.ts).
 */
export type DotsVisual = { type: 'dots'; count: number }
export type PartsVisual = { type: 'parts'; total: number; shaded: number }
export type GridVisual = { type: 'grid'; points: Record<string, [number, number]> }
export type BarChartVisual = { type: 'bar_chart'; data: Record<string, number> }
export type ShapesVisual = { type: 'shapes'; options: string[] }
export type QuestionVisualSpec =
  | DotsVisual
  | PartsVisual
  | GridVisual
  | BarChartVisual
  | ShapesVisual

/** Client-safe question: no answer key, no misconception tags. */
export type Question = {
  item_id: string
  skill_id: string
  seq: number
  type: QuestionType
  stem: string
  options?: AnswerOption[] | null
  lang: string
  translation: Translation
  language_load: 'none' | 'low' | 'high'
  fluency: boolean
  visual?: Record<string, unknown> | null
}

/** Student view uses unknown/probing/assessed; tutor view the engine states. */
export type GraphNodeState =
  | 'unknown'
  | 'probing'
  | 'assessed'
  | 'mastered'
  | 'inferred_mastered'
  | 'gap'
  | 'blocked'

export type SessionStartedResponse = {
  session_id: string
  student_id: string
  status: 'next'
  start_band: number
  max_questions: number
  first_question: Question
  graph_state: Record<string, GraphNodeState>
}

export type AnswerPayload =
  | { chosen_option_id: string; numeric_answer?: never }
  | { numeric_answer: string; chosen_option_id?: never }

/** Deliberately carries no correctness and no misconceptions. */
export type SubmitAnswerResponse = {
  status: 'next' | 'done'
  next_question: Question | null
  questions_asked: number
  graph_state: Record<string, GraphNodeState>
}

export type SkillRef = {
  skill_id: string
  name: string
}

export type ObservedMisconception = {
  id: string
  description: string
  count: number
}

export type PlanReason = {
  code: 'root_cause' | 'blocked_by' | 'unverified_prerequisites'
  skill_ids: string[]
}

export type PlanStep = {
  step: number
  skill_id: string
  name: string
  reason: PlanReason
  reason_text: string
  observed_misconceptions: ObservedMisconception[]
  resources: Resource[]
  suggested_practice: number
}

export type SkillStatus =
  'unknown' | 'mastered' | 'gap' | 'inferred_mastered' | 'blocked'

export type SkillStateOut = {
  skill_id: string
  name: string
  status: SkillStatus
  confidence: number
  source: 'tested' | 'inferred'
  n_items: number
  n_correct: number
}

export type LanguageFlag = {
  skill_id: string
  verbal_item_id: string
  nonverbal_item_id: string
}

export type TutorResultResponse = {
  session_id: string
  student_alias: string
  is_simulated: boolean
  content_version: string
  engine_version: string
  lang: string
  questions_asked: number
  stopped_reason: 'complete' | 'max_questions'
  root_causes: SkillRef[]
  plan: PlanStep[]
  blocked: SkillRef[]
  unverified: SkillRef[]
  misconceptions: ObservedMisconception[]
  skill_states: SkillStateOut[]
  language_flags: LanguageFlag[]
  explanation: { text: string; source: 'template' | 'llm' }
}

/** Student-facing summary: what to practise next, no scores. */
export type NextStepsResponse = {
  session_id: string
  lang: string
  message: string
  next_steps: SkillRef[]
}

export type HeatmapStudent = {
  id: string
  alias: string
  age_band: number
  session_id: string | null
  finished_at: string | null
  is_simulated: boolean | null
  states: Record<string, SkillStatus>
  root_causes: string[]
}

export type HeatmapResponse = {
  cohort: Cohort
  lang: string
  skills: Skill[]
  students: HeatmapStudent[]
}

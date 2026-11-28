// Keep these API contracts in sync with backend/app/schemas.py and docs/API.md.
// Each type mirrors the Pydantic class of the same name in schemas.py
// (Skill, SkillsResponse, QuestionType, Question, CreateSessionResponse,
// SkillState, SubmitAnswerResponse, ProfileItem, PlanStep,
// SessionResultResponse, TeacherStudent, TeacherClassResponse).
// Request bodies (CreateSessionRequest, SubmitAnswerRequest) are built inline
// in client.ts. Question deliberately has no answer field.
export type Skill = {
  id: string
  name: string
  description: string
  domain: string
  prerequisites: string[]
}

export type SkillsResponse = {
  skills: Skill[]
}

export type QuestionType = 'numeric' | 'multiple_choice'

export type Question = {
  id: string
  skill_id: string
  prompt: string
  type: QuestionType
  options?: string[] | null
}

export type CreateSessionResponse = {
  session_id: string
  first_question: Question
}

export type SkillState = 'mastered' | 'gap' | 'probing' | 'unknown'

export type SubmitAnswerResponse = {
  correct: boolean
  finished: boolean
  next_question: Question | null
  graph_state: Record<string, SkillState>
}

export type ProfileItem = {
  skill_id: string
  name: string
  mastery_pct: number
}

export type PlanStep = {
  step: number
  skill_id: string
  title: string
  practice_items: Question[]
}

export type SessionResultResponse = {
  profile: ProfileItem[]
  root_causes: string[]
  explanation: string
  plan: PlanStep[]
}

export type TeacherStudent = {
  id: string
  name: string
  mastery: Record<string, number>
  top_gap: string | null
}

export type TeacherClassResponse = {
  skills: Skill[]
  students: TeacherStudent[]
}

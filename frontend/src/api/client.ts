import type {
  AnswerPayload,
  Cohort,
  ErrorResponse,
  HeatmapResponse,
  NextStepsResponse,
  SessionBriefResponse,
  SessionStartedResponse,
  SessionStatusResponse,
  SkillResourcesResponse,
  SkillsResponse,
  Student,
  SubmitAnswerResponse,
  TutorResultResponse,
} from './types'

/** Fictional demo cohort created by `python -m app.seed`. */
export const DEMO_JOIN_CODE = 'DEMO'
/** The test page has no age input yet; band 3 = school years 5-6 (ages 10-12). */
export const DEFAULT_AGE_BAND = 3

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...init?.headers,
    },
  })

  if (!response.ok) {
    let detail: string
    try {
      const body = (await response.json()) as ErrorResponse
      detail = `${body.error.code}: ${body.error.message}`
    } catch {
      detail = path
    }
    throw new Error(`API request failed (${response.status}) ${detail}`)
  }

  return (await response.json()) as T
}

export const api = {
  getSkills: () => request<SkillsResponse>('/api/skills'),
  getSkillResources: (skillId: string) =>
    request<SkillResourcesResponse>(`/api/skills/${skillId}/resources`),
  createCohort: (name: string, region?: string) =>
    request<Cohort>('/api/cohorts', {
      method: 'POST',
      body: JSON.stringify({ name, region }),
    }),
  createStudent: (
    joinCode: string,
    alias: string,
    age_band: number,
    ui_lang: string,
  ) =>
    request<Student>(`/api/cohorts/${joinCode}/students`, {
      method: 'POST',
      body: JSON.stringify({ alias, age_band, ui_lang }),
    }),
  createSession: (student_id: string, ui_lang?: string) =>
    request<SessionStartedResponse>('/api/sessions', {
      method: 'POST',
      body: JSON.stringify({ student_id, ui_lang }),
    }),
  /** Enrols a pseudonymous student in the DEMO cohort and starts a session. */
  startDemoSession: async (alias: string, ui_lang = 'en') => {
    const student = await api.createStudent(
      DEMO_JOIN_CODE,
      alias,
      DEFAULT_AGE_BAND,
      ui_lang,
    )
    return api.createSession(student.id, ui_lang)
  },
  submitAnswer: (
    sessionId: string,
    item_id: string,
    answer: AnswerPayload,
    response_ms?: number,
  ) =>
    request<SubmitAnswerResponse>(`/api/sessions/${sessionId}/answers`, {
      method: 'POST',
      body: JSON.stringify({ item_id, ...answer, response_ms }),
    }),
  /** This browser's latest session (cookie set by the backend); 404 if none. */
  getCurrentSession: () =>
    request<SessionStatusResponse>('/api/sessions/current'),
  /** "Next learner": forget the session on this device (data stays stored). */
  forgetCurrentSession: () =>
    fetch('/api/sessions/current', { method: 'DELETE' }).then(() => undefined),
  getSession: (sessionId: string) =>
    request<SessionStatusResponse>(`/api/sessions/${sessionId}`),
  getResult: (sessionId: string) =>
    request<TutorResultResponse>(`/api/sessions/${sessionId}/result`),
  /** Timed plan for the next tutoring session (minutes 15-90). */
  getSessionBrief: (sessionId: string, minutes = 30) =>
    request<SessionBriefResponse>(
      `/api/sessions/${sessionId}/brief?minutes=${minutes}`,
    ),
  getNextSteps: (sessionId: string) =>
    request<NextStepsResponse>(`/api/sessions/${sessionId}/next-steps`),
  getCohortHeatmap: (joinCode: string) =>
    request<HeatmapResponse>(`/api/cohorts/${joinCode}/heatmap`),
}

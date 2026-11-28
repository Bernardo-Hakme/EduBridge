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
import type { UiLang } from '../lib/i18n'

/** Fictional demo cohort created by `python -m app.seed`. */
export const DEMO_JOIN_CODE = 'DEMO'
/** Default for the age-band picker: band 3 = school years 5-6 (ages 10-12). */
export const DEFAULT_AGE_BAND = 3
/** Upper bound of `SubmitAnswerRequest.response_ms` in backend/app/schemas.py. */
const MAX_RESPONSE_MS = 3_600_000

/** Error carrying the backend's machine-readable `error.code`. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string | null

  constructor(status: number, code: string | null, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

/**
 * Appends query parameters, skipping undefined values. Language must be sent
 * as `?lang=`: otherwise the browser's Accept-Language beats the session language.
 */
function withQuery(
  path: string,
  params: Record<string, string | number | boolean | undefined>,
): string {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) query.set(key, String(value))
  }
  const text = query.toString()
  return text ? `${path}?${text}` : path
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...init?.headers,
    },
  })

  if (!response.ok) {
    let code: string | null = null
    let detail: string
    try {
      const body = (await response.json()) as ErrorResponse
      code = body.error.code
      detail = `${body.error.code}: ${body.error.message}`
    } catch {
      detail = path
    }
    throw new ApiError(
      response.status,
      code,
      `API request failed (${response.status}) ${detail}`,
    )
  }

  return (await response.json()) as T
}

export const api = {
  getSkills: (opts: { lang?: UiLang; band?: number } = {}) =>
    request<SkillsResponse>(
      withQuery('/api/skills', { lang: opts.lang, band: opts.band }),
    ),
  getSkillResources: (skillId: string, lang?: UiLang) =>
    request<SkillResourcesResponse>(
      withQuery(`/api/skills/${encodeURIComponent(skillId)}/resources`, { lang }),
    ),
  createCohort: (name: string, region?: string) =>
    request<Cohort>('/api/cohorts', {
      method: 'POST',
      body: JSON.stringify({ name, region }),
    }),
  createStudent: (
    joinCode: string,
    alias: string,
    age_band: number,
    ui_lang: UiLang,
  ) =>
    request<Student>(`/api/cohorts/${encodeURIComponent(joinCode)}/students`, {
      method: 'POST',
      body: JSON.stringify({ alias, age_band, ui_lang }),
    }),
  createSession: (student_id: string, ui_lang?: UiLang) =>
    request<SessionStartedResponse>('/api/sessions', {
      method: 'POST',
      body: JSON.stringify({ student_id, ui_lang }),
    }),
  /** Enrols a pseudonymous student in the DEMO cohort and starts a session. */
  startDemoSession: async ({
    alias,
    ageBand = DEFAULT_AGE_BAND,
    uiLang = 'en',
  }: {
    alias: string
    ageBand?: number
    uiLang?: UiLang
  }) => {
    const student = await api.createStudent(
      DEMO_JOIN_CODE,
      alias,
      ageBand,
      uiLang,
    )
    return api.createSession(student.id, uiLang)
  },
  submitAnswer: (
    sessionId: string,
    item_id: string,
    answer: AnswerPayload,
    response_ms?: number,
  ) =>
    request<SubmitAnswerResponse>(`/api/sessions/${sessionId}/answers`, {
      method: 'POST',
      body: JSON.stringify({
        item_id,
        ...answer,
        response_ms:
          response_ms === undefined
            ? undefined
            : Math.min(Math.max(Math.round(response_ms), 0), MAX_RESPONSE_MS),
      }),
    }),
  /** This browser's latest session (cookie set by the backend); 404 if none. */
  getCurrentSession: () =>
    request<SessionStatusResponse>('/api/sessions/current'),
  /** "Next learner": forget the session on this device (data stays stored). */
  forgetCurrentSession: () =>
    fetch('/api/sessions/current', { method: 'DELETE' }).then(() => undefined),
  getSession: (sessionId: string) =>
    request<SessionStatusResponse>(`/api/sessions/${sessionId}`),
  /** Tutor view (scores, misconceptions). */
  getResult: (sessionId: string, lang?: UiLang) =>
    request<TutorResultResponse>(
      withQuery(`/api/sessions/${sessionId}/result`, { lang }),
    ),
  /** Timed plan for the next tutoring session (minutes 15-90). */
  getSessionBrief: (sessionId: string, minutes = 30, lang?: UiLang) =>
    request<SessionBriefResponse>(
      withQuery(`/api/sessions/${sessionId}/brief`, { minutes, lang }),
    ),
  /** Learner view: what to practise next, no scores. */
  getNextSteps: (sessionId: string, lang?: UiLang) =>
    request<NextStepsResponse>(
      withQuery(`/api/sessions/${sessionId}/next-steps`, { lang }),
    ),
  getCohortHeatmap: (joinCode: string, lang?: UiLang) =>
    request<HeatmapResponse>(
      withQuery(`/api/cohorts/${encodeURIComponent(joinCode)}/heatmap`, { lang }),
    ),
}

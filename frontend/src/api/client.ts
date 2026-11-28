import type {
  CreateSessionResponse,
  SessionResultResponse,
  SkillsResponse,
  SubmitAnswerResponse,
  TeacherClassResponse,
} from './types'
import { isAbort } from '../lib/errors'

/** Error raised for failed API calls; `status` is 0 when the server is unreachable. */
export class ApiError extends Error {
  readonly status: number
  readonly detail: string

  constructor(status: number, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

/** Turns a FastAPI `detail` (string or list of `{msg}` validation errors) into text. */
function formatDetail(detail: unknown): string | null {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) =>
        item && typeof item === 'object' && 'msg' in item
          ? String(item.msg)
          : null,
      )
      .filter((message): message is string => message !== null)
    return messages.length > 0 ? messages.join('; ') : null
  }
  return null
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...init?.headers,
      },
    })
  } catch (cause) {
    if (isAbort(cause)) throw cause
    throw new ApiError(
      0,
      'Cannot reach the EduBridge server. Is the backend running on port 8000?',
    )
  }

  if (!response.ok) {
    let detail: string | null = null
    try {
      detail = formatDetail(
        ((await response.json()) as { detail?: unknown }).detail,
      )
    } catch (cause) {
      if (isAbort(cause)) throw cause
      // Non-JSON error body; fall back to the status line below.
    }
    throw new ApiError(
      response.status,
      detail ?? `API request failed (${response.status}): ${path}`,
    )
  }

  try {
    return (await response.json()) as T
  } catch (cause) {
    if (isAbort(cause)) throw cause
    throw new ApiError(response.status, `Invalid JSON from server: ${path}`)
  }
}

/** Encodes a URL path segment so IDs like `../x` cannot change the route. */
const segment = (value: string) => encodeURIComponent(value)

export const api = {
  getSkills: (signal?: AbortSignal) =>
    request<SkillsResponse>('/api/skills', { signal }),
  createSession: (student_name: string) =>
    request<CreateSessionResponse>('/api/sessions', {
      method: 'POST',
      body: JSON.stringify({ student_name }),
    }),
  submitAnswer: (sessionId: string, question_id: string, answer: string) =>
    request<SubmitAnswerResponse>(
      `/api/sessions/${segment(sessionId)}/answers`,
      {
        method: 'POST',
        body: JSON.stringify({ question_id, answer }),
      },
    ),
  getResult: (sessionId: string, signal?: AbortSignal) =>
    request<SessionResultResponse>(
      `/api/sessions/${segment(sessionId)}/result`,
      {
        signal,
      },
    ),
  getTeacherClass: (signal?: AbortSignal) =>
    request<TeacherClassResponse>('/api/teacher/class', { signal }),
}

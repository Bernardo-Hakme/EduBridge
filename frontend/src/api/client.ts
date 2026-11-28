import type {
  CreateSessionResponse,
  SessionResultResponse,
  SkillsResponse,
  SubmitAnswerResponse,
  TeacherClassResponse,
} from './types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...init?.headers,
    },
  })

  if (!response.ok) {
    throw new Error(`API request failed (${response.status}): ${path}`)
  }

  return (await response.json()) as T
}

export const api = {
  getSkills: () => request<SkillsResponse>('/api/skills'),
  createSession: (student_name: string) =>
    request<CreateSessionResponse>('/api/sessions', {
      method: 'POST',
      body: JSON.stringify({ student_name }),
    }),
  submitAnswer: (sessionId: string, question_id: string, answer: string) =>
    request<SubmitAnswerResponse>(`/api/sessions/${sessionId}/answers`, {
      method: 'POST',
      body: JSON.stringify({ question_id, answer }),
    }),
  getResult: (sessionId: string) =>
    request<SessionResultResponse>(`/api/sessions/${sessionId}/result`),
  getTeacherClass: () => request<TeacherClassResponse>('/api/teacher/class'),
}

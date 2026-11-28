import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import type { Question, SkillState } from '../api/types'
import { QuestionCard } from '../components/QuestionCard'
import { SkillGraph } from '../components/SkillGraph'

/** Provides a simple mock diagnostic flow and reflects answer states on the graph. */
export function TestPage() {
  const [studentName, setStudentName] = useState('')
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [question, setQuestion] = useState<Question | null>(null)
  const [graphState, setGraphState] = useState<Record<string, SkillState>>({})
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  async function startSession(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setMessage('')
    try {
      const session = await api.createSession(studentName)
      setSessionId(session.session_id)
      setQuestion(session.first_question)
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Could not start session.')
    } finally {
      setBusy(false)
    }
  }

  async function submitAnswer(answer: string) {
    if (!sessionId || !question) return
    setBusy(true)
    setMessage('')
    try {
      const result = await api.submitAnswer(sessionId, question.id, answer)
      setGraphState(result.graph_state)
      setMessage(
        result.correct ? 'MOCK: Correct response received.' : 'MOCK: Try another step.',
      )
      setQuestion(result.next_question)
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Could not submit answer.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto grid max-w-6xl gap-8 px-5 py-10 lg:grid-cols-2">
      <section className="space-y-5">
        <div>
          <h1 className="text-3xl font-bold">Five-minute diagnostic</h1>
          <p className="mt-2 text-slate-600">The current API responses are clearly marked mock data.</p>
        </div>
        {!sessionId ? (
          <form onSubmit={startSession} className="flex gap-3">
            <input
              aria-label="Student name"
              className="min-w-0 flex-1 rounded-lg border border-slate-300 px-4 py-3"
              onChange={(event) => setStudentName(event.target.value)}
              placeholder="Learner name"
              required
              value={studentName}
            />
            <button
              className="rounded-lg bg-blue-700 px-5 py-3 font-semibold text-white disabled:opacity-50"
              disabled={busy}
            >
              Start
            </button>
          </form>
        ) : question ? (
          <QuestionCard question={question} onSubmit={submitAnswer} disabled={busy} />
        ) : (
          <p className="rounded-xl bg-green-50 p-4 text-green-800">
            Diagnostic mock is complete.{' '}
            <Link className="font-semibold underline" to={`/result/${sessionId}`}>
              View sample result
            </Link>
          </p>
        )}
        {message && <p role="status" className="text-sm text-slate-600">{message}</p>}
      </section>
      <section>
        <h2 className="mb-3 text-xl font-semibold">Graph state updates</h2>
        <SkillGraph graphState={graphState} />
      </section>
    </main>
  )
}

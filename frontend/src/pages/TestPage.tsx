import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import type { AnswerPayload, GraphNodeState, Question } from '../api/types'
import { QuestionCard } from '../components/QuestionCard'
import { SkillGraph } from '../components/SkillGraph'

/** Runs a diagnostic for a pseudonymous learner and shows which skills were probed. */
export function TestPage() {
  const [alias, setAlias] = useState('')
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [question, setQuestion] = useState<Question | null>(null)
  const [graphState, setGraphState] = useState<Record<string, GraphNodeState>>({})
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  async function startSession(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setMessage('')
    try {
      const session = await api.startDemoSession(alias)
      setSessionId(session.session_id)
      setQuestion(session.first_question)
      setGraphState(session.graph_state)
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Could not start session.')
    } finally {
      setBusy(false)
    }
  }

  async function submitAnswer(answer: AnswerPayload) {
    if (!sessionId || !question) return
    setBusy(true)
    setMessage('')
    try {
      const result = await api.submitAnswer(sessionId, question.item_id, answer)
      setGraphState(result.graph_state)
      setMessage(`Answer saved (${result.questions_asked} so far).`)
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
          <p className="mt-2 text-slate-600">
            Use a code or nickname, never a real name. Learners join the fictional DEMO cohort.
          </p>
        </div>
        {!sessionId ? (
          <form onSubmit={startSession} className="flex gap-3">
            <input
              aria-label="Learner alias"
              className="min-w-0 flex-1 rounded-lg border border-slate-300 px-4 py-3"
              maxLength={40}
              onChange={(event) => setAlias(event.target.value)}
              placeholder="Alias, e.g. Lion-7"
              required
              value={alias}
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
            Diagnostic complete.{' '}
            <Link className="font-semibold underline" to={`/result/${sessionId}`}>
              View result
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

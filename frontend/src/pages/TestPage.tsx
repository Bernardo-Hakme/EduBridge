import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import type { Question, SkillState } from '../api/types'
import { MockBadge } from '../components/MockBadge'
import { QuestionCard } from '../components/QuestionCard'
import { SkillGraph } from '../components/SkillGraph'
import { errorMessage } from '../lib/errors'

/** Runs one diagnostic session; the skill graph is shown only once it finishes. */
export function TestPage() {
  const [studentName, setStudentName] = useState('')
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [question, setQuestion] = useState<Question | null>(null)
  const [questionCount, setQuestionCount] = useState(0)
  const [finished, setFinished] = useState(false)
  const [graphState, setGraphState] = useState<Record<string, SkillState>>({})
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  // Synchronous guard: `busy` only blocks the button after a re-render,
  // so a fast double click could otherwise send two requests.
  const inFlight = useRef(false)

  function reset() {
    setStudentName('')
    setSessionId(null)
    setQuestion(null)
    setQuestionCount(0)
    setFinished(false)
    setGraphState({})
    setStatus('')
    setError('')
  }

  async function startSession(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (inFlight.current) return
    inFlight.current = true
    setBusy(true)
    setError('')
    setStatus('')
    try {
      const session = await api.createSession(studentName.trim())
      setSessionId(session.session_id)
      setQuestion(session.first_question)
      setQuestionCount(1)
    } catch (cause) {
      setError(errorMessage(cause, 'Could not start session.'))
    } finally {
      inFlight.current = false
      setBusy(false)
    }
  }

  async function submitAnswer(answer: string) {
    if (!sessionId || !question || inFlight.current) return
    inFlight.current = true
    setBusy(true)
    setError('')
    try {
      const result = await api.submitAnswer(sessionId, question.id, answer)
      setGraphState(result.graph_state)
      // Neutral feedback: a diagnostic should not discourage or bias the learner.
      setStatus('Answer recorded.')
      if (result.finished || result.next_question === null) {
        setFinished(true)
        setQuestion(null)
      } else {
        setQuestion(result.next_question)
        setQuestionCount((count) => count + 1)
      }
    } catch (cause) {
      // Keep the current question so the learner can retry.
      setError(errorMessage(cause, 'Could not submit answer.'))
    } finally {
      inFlight.current = false
      setBusy(false)
    }
  }

  return (
    <main
      className={`mx-auto grid gap-8 px-5 py-10 ${finished ? 'max-w-6xl lg:grid-cols-2' : 'max-w-2xl'}`}
    >
      <section className="space-y-5">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-3xl font-bold">Five-minute diagnostic</h1>
            <MockBadge />
          </div>
          <p className="mt-2 text-slate-600">
            Answer each question as well as you can. It is fine not to know.
          </p>
        </div>
        {!sessionId ? (
          <form onSubmit={startSession} className="flex gap-3">
            <input
              aria-label="Student name"
              className="min-w-0 flex-1 rounded-lg border border-slate-300 px-4 py-3"
              maxLength={120}
              onChange={(event) => setStudentName(event.target.value)}
              placeholder="Learner name"
              required
              value={studentName}
            />
            <button
              className="rounded-lg bg-blue-700 px-5 py-3 font-semibold text-white disabled:opacity-50"
              disabled={busy || !studentName.trim()}
            >
              {busy ? 'Starting…' : 'Start'}
            </button>
          </form>
        ) : finished ? (
          <div className="space-y-3 rounded-xl bg-green-50 p-4 text-green-800">
            <p className="font-semibold">Diagnostic complete.</p>
            <div className="flex flex-wrap gap-3">
              <Link
                className="rounded-lg bg-green-700 px-4 py-2 font-semibold text-white"
                to={`/result/${sessionId}`}
              >
                View results
              </Link>
              <button
                className="rounded-lg border border-green-700 px-4 py-2 font-semibold"
                onClick={reset}
                type="button"
              >
                Start a new learner
              </button>
            </div>
          </div>
        ) : question ? (
          <div className="space-y-2">
            <p className="text-sm font-semibold uppercase text-slate-500">
              Question {questionCount}
            </p>
            <QuestionCard
              key={`${questionCount}-${question.id}`}
              question={question}
              onSubmit={submitAnswer}
              disabled={busy}
            />
          </div>
        ) : null}
        {error && (
          <p
            role="alert"
            className="rounded-lg bg-red-50 p-3 text-sm text-red-800"
          >
            {error}
          </p>
        )}
        {status && !error && (
          <p role="status" className="text-sm text-slate-600">
            {status}
          </p>
        )}
      </section>
      {/* Hidden until the end: live green/red nodes would reveal correctness
          to the learner and bias the remaining answers. */}
      {finished && (
        <section>
          <h2 className="mb-3 text-xl font-semibold">Skill map</h2>
          <SkillGraph graphState={graphState} height={560} />
        </section>
      )}
    </main>
  )
}

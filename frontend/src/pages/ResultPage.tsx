import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError, api } from '../api/client'
import type { SessionResultResponse } from '../api/types'
import { useSkills } from '../api/useSkills'
import { MockBadge } from '../components/MockBadge'
import { PlanList } from '../components/PlanList'
import { ProfileBars } from '../components/ProfileBars'
import { errorMessage, isAbort } from '../lib/errors'

/** Route entry: remounts the view per session so state never leaks between IDs. */
export function ResultPage() {
  const { sessionId = '' } = useParams()
  return <ResultView key={sessionId} sessionId={sessionId} />
}

/** Loads and displays a diagnostic profile, root causes, and recovery plan. */
function ResultView({
  sessionId,
}: {
  /** Session identifier from the URL. */
  sessionId: string
}) {
  const { byId } = useSkills()
  const [result, setResult] = useState<SessionResultResponse | null>(null)
  const [error, setError] = useState<{
    message: string
    notFound: boolean
  } | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    api
      .getResult(sessionId, controller.signal)
      .then(setResult)
      .catch((cause: unknown) => {
        if (isAbort(cause)) return
        setError({
          message: errorMessage(cause, 'Could not load result.'),
          notFound: cause instanceof ApiError && cause.status === 404,
        })
      })
    return () => controller.abort()
  }, [sessionId])

  const skillNames: Record<string, string> = Object.fromEntries(
    Object.values(byId).map((skill) => [skill.id, skill.name]),
  )
  for (const item of result?.profile ?? [])
    skillNames[item.skill_id] = item.name
  const nameOf = (skillId: string) => skillNames[skillId] ?? skillId

  return (
    <main className="mx-auto max-w-5xl space-y-8 px-5 py-10">
      <div className="flex items-center gap-3">
        <h1 className="text-3xl font-bold">Learning profile</h1>
        <MockBadge />
      </div>
      {error && (
        <div role="alert" className="rounded-xl bg-red-50 p-4 text-red-800">
          <p>{error.notFound ? 'Session not found.' : error.message}</p>
          <Link
            className="mt-2 inline-block font-semibold underline"
            to="/test"
          >
            Start a new diagnostic
          </Link>
        </div>
      )}
      {!result && !error && <p className="text-slate-500">Loading result…</p>}
      {result && (
        <>
          <section className="rounded-2xl bg-blue-50 p-6">
            <p className="text-sm font-semibold uppercase text-blue-800">
              Summary
            </p>
            <p className="mt-2 text-lg">{result.explanation}</p>
            <p className="mt-2 text-slate-600">
              Root cause(s):{' '}
              {result.root_causes.map(nameOf).join(', ') || 'none identified'}
            </p>
          </section>
          <section>
            <h2 className="mb-4 text-xl font-semibold">Mastery by skill</h2>
            <ProfileBars
              profile={result.profile}
              highlight={result.root_causes}
            />
          </section>
          <section>
            <h2 className="mb-4 text-xl font-semibold">Recovery plan</h2>
            <PlanList plan={result.plan} skillNames={skillNames} />
          </section>
        </>
      )}
    </main>
  )
}

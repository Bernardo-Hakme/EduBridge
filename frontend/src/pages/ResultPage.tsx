import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api/client'
import type { SessionResultResponse } from '../api/types'
import { PlanList } from '../components/PlanList'
import { ProfileBars } from '../components/ProfileBars'

/** Loads and displays a mock diagnostic profile and recovery plan. */
export function ResultPage() {
  const { sessionId = 'demo-session' } = useParams()
  const [result, setResult] = useState<SessionResultResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .getResult(sessionId)
      .then(setResult)
      .catch((cause: unknown) =>
        setError(cause instanceof Error ? cause.message : 'Could not load result.'),
      )
  }, [sessionId])

  return (
    <main className="mx-auto max-w-5xl space-y-8 px-5 py-10">
      <h1 className="text-3xl font-bold">Learning profile</h1>
      {error && <p className="text-red-700">{error}</p>}
      {!result && !error && <p className="text-slate-500">Loading sample result…</p>}
      {result && (
        <>
          <section className="rounded-2xl bg-blue-50 p-6">
            <p className="text-sm font-semibold uppercase text-blue-800">MOCK explanation</p>
            <p className="mt-2 text-lg">{result.explanation}</p>
            <p className="mt-2 text-slate-600">
              Root cause(s): {result.root_causes.join(', ') || 'none identified'}
            </p>
          </section>
          <section>
            <h2 className="mb-4 text-xl font-semibold">Mastery by skill</h2>
            <ProfileBars profile={result.profile} />
          </section>
          <section>
            <h2 className="mb-4 text-xl font-semibold">Recovery plan</h2>
            <PlanList plan={result.plan} />
          </section>
        </>
      )}
    </main>
  )
}

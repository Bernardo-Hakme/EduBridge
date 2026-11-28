import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, DEFAULT_AGE_BAND } from '../api/client'
import type { AnswerPayload, GraphNodeState, Question } from '../api/types'
import { MachineTranslationBadge } from '../components/MachineTranslationBadge'
import { useI18n } from '../i18n/useI18n'
import { QuestionCard } from '../components/QuestionCard'
import { SkillGraph } from '../components/SkillGraph'
import { StateLegend } from '../components/StateLegend'
import { AGE_BANDS, isUiLang, UI_LANGUAGES, type UiLang } from '../lib/i18n'
import { STUDENT_STATES } from '../lib/skillStateColors'

/** Runs a diagnostic for a pseudonymous learner and shows which skills were probed. */
export function TestPage() {
  const navigate = useNavigate()
  const { t } = useI18n()
  const [alias, setAlias] = useState('')
  const [ageBand, setAgeBand] = useState(DEFAULT_AGE_BAND)
  const [uiLang, setUiLang] = useState<UiLang>('en')
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [question, setQuestion] = useState<Question | null>(null)
  const [graphState, setGraphState] = useState<Record<string, GraphNodeState>>({})
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  // Silent response timing: stored by the backend, never scored, never shown.
  const shownAt = useRef(0)

  useEffect(() => {
    if (question) shownAt.current = performance.now()
  }, [question])

  async function startSession(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setMessage('')
    try {
      const session = await api.startDemoSession({ alias, ageBand, uiLang })
      setSessionId(session.session_id)
      setQuestion(session.first_question)
      setGraphState(session.graph_state)
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : t('test.startError'))
    } finally {
      setBusy(false)
    }
  }

  async function submitAnswer(answer: AnswerPayload) {
    if (!sessionId || !question) return
    setBusy(true)
    setMessage('')
    try {
      const responseMs = performance.now() - shownAt.current
      const result = await api.submitAnswer(
        sessionId,
        question.item_id,
        answer,
        responseMs,
      )
      setGraphState(result.graph_state)
      if (result.status === 'done') {
        setQuestion(null)
        navigate(`/next-steps/${sessionId}?lang=${uiLang}`)
        return
      }
      setMessage(t('test.answerSaved', { count: result.questions_asked }))
      setQuestion(result.next_question)
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : t('test.submitError'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto grid max-w-7xl gap-8 px-5 py-10 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
      <section className="space-y-5">
        <div>
          <h1 className="text-3xl font-bold">{t('test.title')}</h1>
          <p className="mt-2 text-slate-600">
            {t('test.intro')}
          </p>
        </div>
        {!sessionId ? (
          <form onSubmit={startSession} className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
            <label className="block text-sm font-medium text-slate-700">
              {t('test.alias')}
              <input
                className="mt-1 block w-full rounded-lg border border-slate-300 px-4 py-3"
                maxLength={40}
                onChange={(event) => setAlias(event.target.value)}
                placeholder={t('test.aliasPlaceholder')}
                required
                value={alias}
              />
            </label>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block text-sm font-medium text-slate-700">
                {t('test.ageGroup')}
                <select
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-3"
                  onChange={(event) => setAgeBand(Number(event.target.value))}
                  value={ageBand}
                >
                  {AGE_BANDS.map((band) => (
                    <option key={band.band} value={band.band}>
                      {t('ageBand.option', { ages: band.ages, years: band.years })}
                      {band.noExtraContent ? `, ${t('ageBand.noContent')}` : ''}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block text-sm font-medium text-slate-700">
                {t('test.diagnosisLanguage')}
                <select
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-3"
                  onChange={(event) => {
                    if (isUiLang(event.target.value)) setUiLang(event.target.value)
                  }}
                  value={uiLang}
                >
                  {UI_LANGUAGES.map((language) => (
                    <option key={language.code} value={language.code}>
                      {language.label}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <p className="text-xs text-slate-500">
              {t('test.placementNote')}
            </p>
            <MachineTranslationBadge lang={uiLang} />
            <button
              className="block rounded-lg bg-blue-700 px-5 py-3 font-semibold text-white disabled:opacity-50"
              disabled={busy || !alias.trim()}
            >
              {t('test.start')}
            </button>
          </form>
        ) : question ? (
          <QuestionCard
            disabled={busy}
            key={question.item_id}
            onSubmit={submitAnswer}
            question={question}
          />
        ) : (
          <p className="rounded-xl bg-green-50 p-4 text-green-800">
            {t('test.complete')}{' '}
            <Link className="font-semibold underline" to={`/next-steps/${sessionId}?lang=${uiLang}`}>
              {t('test.seeNextSteps')}
            </Link>
          </p>
        )}
        {message && <p role="status" className="text-sm text-slate-600">{message}</p>}
      </section>
      <section className="space-y-3">
        <h2 className="text-xl font-semibold">{t('test.graphTitle')}</h2>
        <StateLegend states={STUDENT_STATES} />
        <SkillGraph graphState={graphState} height={520} lang={uiLang} />
      </section>
    </main>
  )
}

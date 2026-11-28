import { useEffect, useMemo, useState } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import type { GraphNodeState, SkillRef, TutorResultResponse } from '../api/types'
import { MachineTranslationBadge } from '../components/MachineTranslationBadge'
import { PlanList } from '../components/PlanList'
import { ProfileBars } from '../components/ProfileBars'
import { SimulatedBanner } from '../components/SimulatedBanner'
import { SkillGraph } from '../components/SkillGraph'
import { StateLegend } from '../components/StateLegend'
import { useI18n } from '../i18n/useI18n'
import { isUiLang } from '../lib/i18n'
import { ALL_STATES } from '../lib/skillStateColors'

function SkillRefList({ title, skills }: { title: string; skills: SkillRef[] }) {
  if (skills.length === 0) return null
  return (
    <div>
      <h3 className="font-semibold">{title}</h3>
      <p className="text-slate-600">
        {skills.map((skill) => `${skill.name} (${skill.skill_id})`).join(', ')}
      </p>
    </div>
  )
}

/** Loads and displays the tutor-facing diagnostic result and recovery plan. */
export function ResultPage() {
  const { sessionId = '' } = useParams()
  const { t, uiLang } = useI18n()
  const [searchParams] = useSearchParams()
  const langParam = searchParams.get('lang')
  // An explicit ?lang= (the session's language) wins; otherwise the site language.
  const lang = isUiLang(langParam) ? langParam : uiLang
  const [result, setResult] = useState<TutorResultResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    api
      .getResult(sessionId, lang)
      .then((response) => {
        if (active) setResult(response)
      })
      .catch((cause: unknown) => {
        // Empty string = no server message; rendered as the translated fallback.
        if (active) setError(cause instanceof Error ? cause.message : '')
      })
    return () => {
      active = false
    }
  }, [sessionId, lang])

  const graphState = useMemo<Record<string, GraphNodeState>>(
    () =>
      Object.fromEntries(
        (result?.skill_states ?? []).map((state) => [state.skill_id, state.status]),
      ),
    [result],
  )

  return (
    <main className="mx-auto max-w-6xl space-y-8 px-5 py-10">
      <div>
        <p className="text-sm font-semibold uppercase text-blue-700">{t('result.kicker')}</p>
        <h1 className="mt-1 text-3xl font-bold">
          {result ? t('result.titleFor', { alias: result.student_alias }) : t('result.title')}
          {result?.is_simulated && (
            <span className="ml-3 align-middle text-base font-bold uppercase text-fuchsia-700">
              {t('result.simulatedTag')}
            </span>
          )}
        </h1>
      </div>
      {error !== null && <p className="text-red-700">{error || t('result.loadError')}</p>}
      {!result && error === null && <p className="text-slate-500">{t('result.loading')}</p>}
      {result && (
        <>
          {result.is_simulated && <SimulatedBanner />}
          <MachineTranslationBadge lang={result.lang} />
          <section className="rounded-2xl bg-blue-50 p-6">
            <p className="text-sm font-semibold uppercase text-blue-800">
              {result.is_simulated ? t('result.simulatedPrefix') : ''}
              {t('result.explanation', { source: result.explanation.source })}
            </p>
            <p className="mt-2 text-lg">{result.explanation.text}</p>
            <p className="mt-2 text-slate-600">
              {t('result.rootCauses')}{' '}
              {result.root_causes.map((skill) => skill.name).join(', ') ||
                t('result.noneIdentified')}
            </p>
            <p className="mt-1 text-sm text-slate-500">
              {t('result.questionsAsked', { count: result.questions_asked })} ·{' '}
              {result.stopped_reason === 'complete'
                ? t('result.stoppedComplete')
                : t('result.stoppedMax')}
            </p>
          </section>
          <section>
            <h2 className="mb-4 text-xl font-semibold">{t('result.path')}</h2>
            <PlanList plan={result.plan} />
          </section>
          {(result.blocked.length > 0 ||
            result.unverified.length > 0 ||
            result.language_flags.length > 0) && (
            <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-6">
              <SkillRefList skills={result.blocked} title={t('result.blocked')} />
              <SkillRefList skills={result.unverified} title={t('result.unverified')} />
              {result.language_flags.length > 0 && (
                <div>
                  <h3 className="font-semibold">{t('result.languageBarrier')}</h3>
                  <p className="text-slate-600">
                    {t('result.languageBarrierText')}{' '}
                    {result.language_flags.map((flag) => flag.skill_id).join(', ')}
                  </p>
                </div>
              )}
            </section>
          )}
          <section className="space-y-3">
            <h2 className="text-xl font-semibold">{t('result.graph')}</h2>
            <StateLegend states={ALL_STATES} />
            <SkillGraph graphState={graphState} lang={lang} />
          </section>
          <section>
            <h2 className="mb-4 text-xl font-semibold">{t('result.answersPerStrand')}</h2>
            <ProfileBars profile={result.skill_states} />
          </section>
          <p className="text-xs text-slate-500">
            {t('result.versions', {
              content: result.content_version,
              engine: result.engine_version,
            })}
          </p>
        </>
      )}
    </main>
  )
}

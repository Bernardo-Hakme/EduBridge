import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ApiError, api } from '../api/client'
import type { NextStepsResponse } from '../api/types'
import { MachineTranslationBadge } from '../components/MachineTranslationBadge'
import { useI18n } from '../i18n/useI18n'
import { isUiLang } from '../lib/i18n'

/**
 * Learner-facing end of a diagnostic: a short message and up to two skills to
 * practise. Deliberately no scores, states, counts or misconceptions.
 */
export function NextStepsPage() {
  const { sessionId = '' } = useParams()
  const { t, uiLang } = useI18n()
  const [searchParams] = useSearchParams()
  const langParam = searchParams.get('lang')
  // The session's language from the URL; the site language only as a fallback.
  const lang = isUiLang(langParam) ? langParam : uiLang
  const [data, setData] = useState<NextStepsResponse | null>(null)
  const [error, setError] = useState<
    { kind: 'notFinished' } | { kind: 'other'; message: string } | null
  >(null)

  useEffect(() => {
    let active = true
    api
      .getNextSteps(sessionId, lang)
      .then((response) => {
        if (active) setData(response)
      })
      .catch((cause: unknown) => {
        if (!active) return
        // Store a kind, translate at render time (follows a language switch).
        if (cause instanceof ApiError && cause.code === 'session_not_finished') {
          setError({ kind: 'notFinished' })
        } else {
          setError({ kind: 'other', message: cause instanceof Error ? cause.message : '' })
        }
      })
    return () => {
      active = false
    }
  }, [sessionId, lang])

  const errorText =
    error === null
      ? null
      : error.kind === 'notFinished'
        ? t('nextSteps.notFinished')
        : error.message || t('nextSteps.loadError')

  const resultLink = `/result/${sessionId}?lang=${lang}`

  return (
    <main className="mx-auto max-w-2xl space-y-8 px-5 py-12">
      {errorText && <p className="rounded-xl bg-amber-50 p-4 text-amber-900">{errorText}</p>}
      {!data && !error && <p className="text-slate-500">{t('common.loading')}</p>}
      {data && (
        <section className="space-y-5 rounded-3xl bg-white p-8 shadow-sm ring-1 ring-slate-200">
          <p className="text-4xl" aria-hidden="true">
            🎉
          </p>
          <h1 className="text-3xl font-bold text-slate-900">{t('nextSteps.title')}</h1>
          <MachineTranslationBadge lang={data.lang} />
          <p className="text-lg leading-8 text-slate-700">{data.message}</p>
          {data.next_steps.length > 0 && (
            <ol className="space-y-3">
              {data.next_steps.map((step, index) => (
                <li
                  className="flex items-center gap-4 rounded-2xl bg-blue-50 px-5 py-4"
                  key={step.skill_id}
                >
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-blue-700 font-bold text-white">
                    {index + 1}
                  </span>
                  <span className="text-lg font-semibold text-blue-950">{step.name}</span>
                </li>
              ))}
            </ol>
          )}
        </section>
      )}
      <footer className="border-t border-slate-200 pt-4 text-sm text-slate-500">
        {t('nextSteps.forTutors')}{' '}
        <Link className="font-medium underline" to={resultLink}>
          {t('nextSteps.fullResult')}
        </Link>
      </footer>
    </main>
  )
}

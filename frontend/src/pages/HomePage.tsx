import { SkillGraph } from '../components/SkillGraph'
import { StateLegend } from '../components/StateLegend'
import { useI18n } from '../i18n/useI18n'
import { TUTOR_STATES } from '../lib/skillStateColors'

/** Introduces the product and renders the live skills API graph. */
export function HomePage() {
  const { t, uiLang } = useI18n()
  return (
    <main className="mx-auto max-w-6xl space-y-8 px-5 py-10">
      <section className="max-w-3xl">
        <p className="font-semibold uppercase tracking-wide text-blue-700">
          {t('home.kicker')}
        </p>
        <h1 className="mt-3 text-4xl font-bold tracking-tight text-slate-950">
          {t('home.title')}
        </h1>
        <p className="mt-4 text-lg leading-8 text-slate-600">{t('home.intro')}</p>
      </section>
      <section>
        <div className="mb-4">
          <h2 className="text-2xl font-bold">{t('home.graphTitle', { count: 23 })}</h2>
          {/* No live session here, so `probing`/`assessed` never occur: tutor states only. */}
          <div className="mt-2">
            <StateLegend states={TUTOR_STATES} />
          </div>
        </div>
        <SkillGraph lang={uiLang} />
      </section>
    </main>
  )
}

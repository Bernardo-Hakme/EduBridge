import { useI18n } from '../i18n/useI18n'

/** Full-width notice for results produced by a synthetic learner. */
export function SimulatedBanner({ children }: { children?: React.ReactNode }) {
  const { t } = useI18n()
  return (
    <div
      role="note"
      className="rounded-xl border-2 border-dashed border-fuchsia-400 bg-fuchsia-50 px-5 py-3 text-fuchsia-900"
    >
      <p className="font-bold uppercase tracking-wide">{t('sim.title')}</p>
      <p className="text-sm">{children ?? t('sim.body')}</p>
    </div>
  )
}

/** Small pill marking one simulated row or session. */
export function SimulatedChip() {
  const { t } = useI18n()
  return (
    <span className="ml-2 inline-block rounded-full bg-fuchsia-100 px-2 py-0.5 text-[11px] font-bold uppercase tracking-wide text-fuchsia-800">
      {t('sim.chip')}
    </span>
  )
}

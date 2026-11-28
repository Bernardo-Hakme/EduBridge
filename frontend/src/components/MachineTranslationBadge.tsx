import type { Translation } from '../api/types'
import { useI18n } from '../i18n/useI18n'
import { isMachineLang } from '../lib/i18n'

/**
 * The one notice for machine-translated content (docs/API.md: all `de`/`uk`
 * text is `machine` and must be labelled). Without a `translation` label the
 * language decides, for responses that only carry `lang`. Whether it shows
 * depends on the content, never on the site UI language.
 */
export function MachineTranslationBadge({
  lang,
  translation,
  compact = false,
}: {
  /** Language of the shown text. */
  lang: string
  /** Backend label, when the payload has one. */
  translation?: Translation
  /** Short pill instead of a full sentence. */
  compact?: boolean
}) {
  const { t } = useI18n()
  const machine =
    translation === undefined ? isMachineLang(lang) : translation === 'machine'
  if (!machine) return null
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 font-medium text-amber-900 ${
        compact ? 'whitespace-nowrap px-2 py-0.5 text-[11px]' : 'px-3 py-1 text-xs'
      }`}
      title={t('badge.machineTitle')}
    >
      <span aria-hidden="true">⚠</span>
      {t(compact ? 'badge.machineShort' : 'badge.machine', { lang })}
    </span>
  )
}

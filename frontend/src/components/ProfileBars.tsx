import type { SkillStateOut } from '../api/types'
import { useI18n } from '../i18n/useI18n'
import { accuracyColor } from '../lib/skillStateColors'
import { strandTotals } from '../lib/strands'

/**
 * Right answers out of answers given, summed per strand (Number, Fractions,
 * Ratio, Algebra, Geometry, Data, Text Problems), tutor view. The fill width is
 * exactly right / total; its colour runs red → orange → yellow → light green →
 * green. Strands without answers show "Not asked": zero answers is not zero
 * accuracy.
 */
export function ProfileBars({
  profile,
}: {
  /** Skill states from a tutor result (uses `skill_id`, `n_items`, `n_correct`). */
  profile: SkillStateOut[]
}) {
  const { t } = useI18n()
  return (
    <div className="space-y-4">
      {strandTotals(profile).map(({ prefix, right, total }) => {
        const name = t(`strand.${prefix}`)
        const ratio = total > 0 ? right / total : null
        const label =
          ratio === null ? t('profile.notAsked') : t('profile.rightOfTotal', { right, total })
        return (
          <div key={prefix}>
            <div className="mb-1 flex justify-between gap-4 text-sm">
              <span className="font-medium text-slate-800">{name}</span>
              <span
                className={`shrink-0 tabular-nums ${
                  ratio === null ? 'text-slate-500' : 'font-semibold text-slate-800'
                }`}
              >
                {label}
              </span>
            </div>
            <div
              aria-label={name}
              aria-valuemax={total}
              aria-valuemin={0}
              aria-valuenow={right}
              aria-valuetext={
                ratio === null ? t('profile.notAsked') : t('profile.valueText', { right, total })
              }
              className={`h-3 overflow-hidden rounded-full ${
                ratio === null
                  ? 'border border-dashed border-slate-300 bg-transparent'
                  : 'bg-slate-200'
              }`}
              role="progressbar"
            >
              {ratio !== null && ratio > 0 && (
                <div
                  className="h-full rounded-full transition-[width]"
                  style={{
                    width: `${ratio * 100}%`,
                    backgroundColor: accuracyColor(ratio),
                    // Edge for the light yellow/lime fills against the grey track.
                    boxShadow: 'inset 0 0 0 1px rgba(15, 23, 42, 0.25)',
                  }}
                />
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}

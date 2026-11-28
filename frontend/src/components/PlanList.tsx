import type { PlanReason, PlanStep } from '../api/types'
import { useI18n } from '../i18n/useI18n'
import { ResourceLinks } from './ResourceLinks'

const REASON_CHIP_CLASSES: Record<PlanReason['code'], string> = {
  root_cause: 'bg-red-100 text-red-800',
  blocked_by: 'bg-violet-100 text-violet-800',
  unverified_prerequisites: 'bg-slate-100 text-slate-700',
}

/** Lists the ordered recovery steps with reasons, observed errors and resources. */
export function PlanList({
  plan,
}: {
  /** Recovery plan rows from the API. */ plan: PlanStep[]
}) {
  const { t } = useI18n()
  if (plan.length === 0) {
    return (
      <p className="text-slate-600">
        {t('plan.noGaps')}
      </p>
    )
  }
  return (
    <ol className="space-y-4">
      {plan.map((item) => {
        return (
          <li
            className="rounded-xl border border-slate-200 bg-white p-5"
            key={item.step}
          >
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-semibold">
                {item.step}. {item.name}{' '}
                <span className="font-normal text-slate-500">({item.skill_id})</span>
              </p>
              <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${REASON_CHIP_CLASSES[item.reason.code]}`}>
                {t(`plan.reason.${item.reason.code}`)}
                {item.reason.skill_ids.length > 0 && `: ${item.reason.skill_ids.join(', ')}`}
              </span>
            </div>
            <p className="mt-1 text-sm text-slate-600">{item.reason_text}</p>
            <p className="mt-1 text-sm text-slate-500">
              {t('plan.practice', { count: item.suggested_practice })}
            </p>
            {item.observed_misconceptions.length > 0 && (
              <ul className="mt-2 list-inside list-disc text-sm text-slate-600">
                {item.observed_misconceptions.map((misconception) => (
                  <li key={misconception.id}>
                    {misconception.description} ({misconception.count}×)
                  </li>
                ))}
              </ul>
            )}
            <ResourceLinks
              resources={item.resources}
              skillId={item.skill_id}
              skillName={item.name}
            />
          </li>
        )
      })}
    </ol>
  )
}

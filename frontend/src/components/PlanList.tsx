import type { PlanStep } from '../api/types'

/** Lists the ordered recovery steps with reasons, observed errors and resources. */
export function PlanList({
  plan,
}: {
  /** Recovery plan rows from the API. */ plan: PlanStep[]
}) {
  if (plan.length === 0) {
    return (
      <p className="text-slate-600">
        No gaps found in the skills that were checked.
      </p>
    )
  }
  return (
    <ol className="space-y-4">
      {plan.map((item) => (
        <li
          className="rounded-xl border border-slate-200 bg-white p-5"
          key={item.step}
        >
          <p className="font-semibold">
            {item.step}. {item.name}
          </p>
          <p className="mt-1 text-sm text-slate-600">
            {item.reason_text} Suggested practice: {item.suggested_practice}{' '}
            items.
          </p>
          {item.observed_misconceptions.length > 0 && (
            <ul className="mt-2 list-inside list-disc text-slate-600">
              {item.observed_misconceptions.map((misconception) => (
                <li key={misconception.id}>
                  {misconception.description} ({misconception.count}x)
                </li>
              ))}
            </ul>
          )}
          {item.resources.length > 0 && (
            <ul className="mt-2 list-inside list-disc text-sm">
              {item.resources.map((resource) => (
                <li key={resource.url ?? resource.title}>
                  <a className="underline" href={resource.url ?? undefined}>
                    {resource.title}
                  </a>
                </li>
              ))}
            </ul>
          )}
        </li>
      ))}
    </ol>
  )
}

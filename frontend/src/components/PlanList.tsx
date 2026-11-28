import type { PlanStep } from '../api/types'

/** Lists the ordered recovery steps and their client-safe practice prompts. */
export function PlanList({
  plan,
  skillNames = {},
}: {
  /** Recovery plan rows from the API. */
  plan: PlanStep[]
  /** Display names indexed by skill ID. */
  skillNames?: Record<string, string>
}) {
  if (plan.length === 0) {
    return (
      <p className="text-slate-500">
        No recovery steps needed — all assessed skills are mastered.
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
            {item.step}. {item.title}
          </p>
          <p className="text-sm text-slate-500">
            Skill: {skillNames[item.skill_id] ?? item.skill_id}
          </p>
          {item.practice_items.length > 0 && (
            <ul className="mt-2 list-inside list-disc text-slate-600">
              {item.practice_items.map((question) => (
                <li key={question.id}>{question.prompt}</li>
              ))}
            </ul>
          )}
        </li>
      ))}
    </ol>
  )
}

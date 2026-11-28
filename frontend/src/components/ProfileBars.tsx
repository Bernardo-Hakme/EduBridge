import type { ProfileItem } from '../api/types'

/** Shows the mastery percentage for each skill in a learner profile. */
export function ProfileBars({
  profile,
  highlight = [],
}: {
  /** Mastery rows from a result response. */
  profile: ProfileItem[]
  /** Skill IDs to emphasise, such as root-cause gaps. */
  highlight?: string[]
}) {
  if (profile.length === 0) {
    return <p className="text-slate-500">No skills assessed.</p>
  }

  return (
    <div className="space-y-4">
      {profile.map((item) => {
        const pct = Math.min(100, Math.max(0, item.mastery_pct))
        const isHighlighted = highlight.includes(item.skill_id)
        return (
          <div key={item.skill_id}>
            <div className="mb-1 flex justify-between text-sm">
              <span
                className={
                  isHighlighted ? 'font-semibold text-red-700' : undefined
                }
              >
                {item.name}
                {isHighlighted && ' · root cause'}
              </span>
              <span>{pct}%</span>
            </div>
            <div className="h-3 rounded-full bg-slate-200">
              <div
                className={`h-3 rounded-full ${isHighlighted ? 'bg-red-600' : 'bg-blue-600'}`}
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>
        )
      })}
    </div>
  )
}

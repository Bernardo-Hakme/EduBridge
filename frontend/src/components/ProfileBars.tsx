import type { ProfileItem } from '../api/types'

/** Shows the sample mastery percentage for each skill in a learner profile. */
export function ProfileBars({ profile }: { /** Mastery rows from a result response. */ profile: ProfileItem[] }) {
  return (
    <div className="space-y-4">
      {profile.map((item) => (
        <div key={item.skill_id}>
          <div className="mb-1 flex justify-between text-sm">
            <span>{item.name}</span>
            <span>{item.mastery_pct}%</span>
          </div>
          <div className="h-3 rounded-full bg-slate-200">
            <div
              className="h-3 rounded-full bg-blue-600"
              style={{ width: `${item.mastery_pct}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  )
}

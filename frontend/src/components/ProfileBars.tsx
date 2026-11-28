import type { SkillStateOut } from '../api/types'
import { skillStateColors } from '../lib/skillStateColors'

/** Shows each assessed skill's engine state and heuristic confidence (tutor view). */
export function ProfileBars({
  profile,
}: {
  /** Skill states from a tutor result. */ profile: SkillStateOut[]
}) {
  return (
    <div className="space-y-4">
      {profile.map((item) => (
        <div key={item.skill_id}>
          <div className="mb-1 flex justify-between text-sm">
            <span>{item.name}</span>
            <span>
              {item.status.replace('_', ' ')} · {item.source} · confidence{' '}
              {Math.round(item.confidence * 100)}%
            </span>
          </div>
          <div className="h-3 rounded-full bg-slate-200">
            <div
              className="h-3 rounded-full"
              style={{
                width: `${Math.round(item.confidence * 100)}%`,
                backgroundColor: skillStateColors[item.status],
              }}
            />
          </div>
        </div>
      ))}
    </div>
  )
}

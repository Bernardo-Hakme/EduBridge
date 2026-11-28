import type { HeatmapStudent, Skill } from '../api/types'
import { skillStateColors } from '../lib/skillStateColors'

/** Renders a cohort as learner-by-skill status cells from each latest session. */
export function ClassHeatmap({
  skills,
  students,
}: {
  /** Skill columns in the class heatmap. */
  skills: Skill[]
  /** Learner rows; simulated rows are labelled. */
  students: HeatmapStudent[]
}) {
  const names = Object.fromEntries(
    skills.map((skill) => [skill.id, skill.name]),
  )
  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
      <table className="w-full border-collapse text-left text-sm">
        <thead className="bg-slate-100">
          <tr>
            <th className="p-3">Learner</th>
            {skills.map((skill) => (
              <th className="min-w-32 p-3" key={skill.id} title={skill.name}>
                {skill.id}
              </th>
            ))}
            <th className="p-3">Root causes</th>
          </tr>
        </thead>
        <tbody>
          {students.map((student) => (
            <tr className="border-t border-slate-100" key={student.id}>
              <th className="p-3 font-medium">
                {student.alias}
                {student.is_simulated && (
                  <span className="ml-1 text-xs text-slate-500">
                    (simulated)
                  </span>
                )}
              </th>
              {skills.map((skill) => {
                const status = student.states[skill.id] ?? 'unknown'
                return (
                  <td className="p-3" key={skill.id}>
                    <span
                      className="rounded-md px-2 py-1 font-semibold text-white"
                      style={{ backgroundColor: skillStateColors[status] }}
                    >
                      {status.replace('_', ' ')}
                    </span>
                  </td>
                )
              })}
              <td className="p-3">
                {student.root_causes.map((id) => names[id] ?? id).join(', ') ||
                  '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

import type { Skill, TeacherStudent } from '../api/types'

/** Renders the class as learner-by-skill mastery cells. */
export function ClassHeatmap({
  skills,
  students,
}: {
  /** Skill columns in the class heatmap. */
  skills: Skill[]
  /** Fictional or live learner rows. */
  students: TeacherStudent[]
}) {
  if (students.length === 0) {
    return <p className="text-slate-500">No learners yet.</p>
  }

  const skillName = (skillId: string) =>
    skills.find((skill) => skill.id === skillId)?.name ?? skillId

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
      <table className="w-full border-collapse text-left text-sm">
        <thead className="bg-slate-100">
          <tr>
            <th className="sticky left-0 bg-slate-100 p-3">Learner</th>
            {skills.map((skill) => (
              <th className="min-w-32 p-3" key={skill.id}>
                {skill.name}
              </th>
            ))}
            <th className="p-3">Top gap</th>
          </tr>
        </thead>
        <tbody>
          {students.map((student) => (
            <tr className="border-t border-slate-100" key={student.id}>
              <th className="sticky left-0 bg-white p-3 font-medium">
                {student.name}
              </th>
              {skills.map((skill) => {
                const mastery = student.mastery[skill.id]
                return (
                  <td className="p-3" key={skill.id}>
                    {mastery === undefined ? (
                      <span
                        className="rounded-md bg-slate-100 px-2 py-1 text-slate-400"
                        title="Not assessed"
                      >
                        —
                      </span>
                    ) : (
                      <span
                        className="rounded-md px-2 py-1 font-semibold"
                        style={{
                          backgroundColor: `rgba(34, 197, 94, ${0.12 + Math.min(100, Math.max(0, mastery)) / 150})`,
                        }}
                      >
                        {mastery}%
                      </span>
                    )}
                  </td>
                )
              })}
              <td className="p-3">
                {student.top_gap ? skillName(student.top_gap) : '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

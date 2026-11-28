import { Link } from 'react-router-dom'
import type { HeatmapStudent, Skill } from '../api/types'
import { useI18n } from '../i18n/useI18n'
import { skillStateTheme } from '../lib/skillStateColors'
import { SimulatedChip } from './SimulatedBanner'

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
  const { t } = useI18n()
  const names = Object.fromEntries(
    skills.map((skill) => [skill.id, skill.name]),
  )
  return (
    // Wider than the page column, centred, with a 3rem margin to each screen
    // edge and at most 1440px wide; scrolls sideways only on small screens.
    <div className="relative left-1/2 w-[min(1440px,calc(100vw-6rem))] -translate-x-1/2 overflow-x-auto rounded-xl border border-slate-200 bg-white">
      <table className="w-full border-collapse text-left text-sm">
        <thead className="bg-slate-100">
          <tr>
            <th className="sticky left-0 z-10 bg-slate-100 p-3">{t('heatmap.learner')}</th>
            {skills.map((skill) => (
              <th className="px-[5px] py-2 text-center" key={skill.id} title={skill.name}>
                {skill.id}
              </th>
            ))}
            <th className="p-3">{t('heatmap.rootCauses')}</th>
          </tr>
        </thead>
        <tbody>
          {students.map((student) => {
            const noSession = student.session_id === null
            return (
              <tr className="border-t border-slate-100" key={student.id}>
                <th className="sticky left-0 z-10 whitespace-nowrap bg-white p-3 font-medium">
                  {student.session_id ? (
                    <Link className="underline" to={`/result/${student.session_id}`}>
                      {student.alias}
                    </Link>
                  ) : (
                    student.alias
                  )}
                  {student.is_simulated && <SimulatedChip />}
                  {noSession && (
                    <span className="ml-2 text-xs font-normal text-slate-500">
                      {t('heatmap.noSession')}
                    </span>
                  )}
                </th>
                {skills.map((skill) => {
                  const status = student.states[skill.id] ?? 'unknown'
                  const theme = skillStateTheme[status]
                  const label = t(`state.${status}`)
                  return (
                    <td className="px-[5px] py-1 text-center" key={skill.id}>
                      <span
                        aria-label={`${skill.id}: ${label}`}
                        className="inline-flex h-7 w-8 items-center justify-center rounded-md text-xs font-bold text-white"
                        role="img"
                        style={
                          noSession
                            ? { backgroundColor: '#f1f5f9' }
                            : {
                                backgroundColor: theme.solid,
                                outline: theme.dashed ? `1.5px dashed ${theme.solid}` : undefined,
                                outlineOffset: theme.dashed ? 1.5 : undefined,
                              }
                        }
                        title={`${skill.name}: ${label}`}
                      >
                        {noSession ? '' : theme.glyph}
                      </span>
                    </td>
                  )
                })}
                <td className="p-3">
                  <div className="w-40">
                    {student.root_causes.map((id) => names[id] ?? id).join(', ') ||
                      '—'}
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

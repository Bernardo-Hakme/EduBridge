import { useEffect, useState } from 'react'
import { api, DEMO_JOIN_CODE } from '../api/client'
import type { HeatmapResponse } from '../api/types'
import { ClassHeatmap } from '../components/ClassHeatmap'
import { MachineTranslationBadge } from '../components/MachineTranslationBadge'
import { SimulatedBanner } from '../components/SimulatedBanner'
import { StateLegend } from '../components/StateLegend'
import { useI18n } from '../i18n/useI18n'
import { TUTOR_STATES } from '../lib/skillStateColors'

/** Loads the DEMO cohort heatmap (fictional learners, simulated answers). */
export function TeacherPage() {
  const { t, uiLang } = useI18n()
  const [classData, setClassData] = useState<HeatmapResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    api
      .getCohortHeatmap(DEMO_JOIN_CODE, uiLang)
      .then((response) => {
        if (active) setClassData(response)
      })
      .catch((cause: unknown) => {
        // Empty string = no server message; rendered as the translated fallback.
        if (active) setError(cause instanceof Error ? cause.message : '')
      })
    return () => {
      active = false
    }
  }, [uiLang])

  const anySimulated = classData?.students.some((student) => student.is_simulated)
  const machine = classData?.skills.some((skill) => skill.translation === 'machine')

  return (
    <main className="mx-auto max-w-7xl space-y-5 px-5 py-10">
      <div>
        <p className="text-sm font-semibold uppercase text-blue-700">{t('teacher.kicker')}</p>
        <h1 className="mt-2 text-3xl font-bold">{t('teacher.title')}</h1>
      </div>
      {error !== null && <p className="text-red-700">{error || t('teacher.loadError')}</p>}
      {!classData && error === null && <p className="text-slate-500">{t('teacher.loading')}</p>}
      {classData && (
        <>
          {anySimulated && <SimulatedBanner>{t('teacher.simulatedNote')}</SimulatedBanner>}
          {machine && <MachineTranslationBadge lang={classData.lang} translation="machine" />}
          <StateLegend states={TUTOR_STATES} />
          <ClassHeatmap skills={classData.skills} students={classData.students} />
        </>
      )}
    </main>
  )
}

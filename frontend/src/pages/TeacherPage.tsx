import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { TeacherClassResponse } from '../api/types'
import { ClassHeatmap } from '../components/ClassHeatmap'

/** Loads the sample class data and displays its skill mastery heatmap. */
export function TeacherPage() {
  const [classData, setClassData] = useState<TeacherClassResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .getTeacherClass()
      .then(setClassData)
      .catch((cause: unknown) =>
        setError(cause instanceof Error ? cause.message : 'Could not load class.'),
      )
  }, [])

  return (
    <main className="mx-auto max-w-6xl space-y-5 px-5 py-10">
      <div>
        <p className="text-sm font-semibold uppercase text-blue-700">Teacher view · MOCK</p>
        <h1 className="mt-2 text-3xl font-bold">Class skill snapshot</h1>
      </div>
      {error && <p className="text-red-700">{error}</p>}
      {!classData && !error && <p className="text-slate-500">Loading sample class…</p>}
      {classData && (
        <ClassHeatmap skills={classData.skills} students={classData.students} />
      )}
    </main>
  )
}

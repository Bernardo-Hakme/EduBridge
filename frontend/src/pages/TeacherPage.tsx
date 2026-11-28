import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { TeacherClassResponse } from '../api/types'
import { ClassHeatmap } from '../components/ClassHeatmap'
import { MockBadge } from '../components/MockBadge'
import { errorMessage, isAbort } from '../lib/errors'

/** Loads the class data and displays its skill mastery heatmap. */
export function TeacherPage() {
  const [classData, setClassData] = useState<TeacherClassResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    api
      .getTeacherClass(controller.signal)
      .then(setClassData)
      .catch((cause: unknown) => {
        if (!isAbort(cause))
          setError(errorMessage(cause, 'Could not load class.'))
      })
    return () => controller.abort()
  }, [])

  return (
    <main className="mx-auto max-w-6xl space-y-5 px-5 py-10">
      <div>
        <div className="flex items-center gap-3">
          <p className="text-sm font-semibold uppercase text-blue-700">
            Teacher view
          </p>
          <MockBadge />
        </div>
        <h1 className="mt-2 text-3xl font-bold">Class skill snapshot</h1>
      </div>
      {error && (
        <p role="alert" className="text-red-700">
          {error}
        </p>
      )}
      {!classData && !error && <p className="text-slate-500">Loading class…</p>}
      {classData && (
        <ClassHeatmap skills={classData.skills} students={classData.students} />
      )}
    </main>
  )
}

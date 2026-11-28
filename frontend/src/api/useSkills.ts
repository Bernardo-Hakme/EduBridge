import { useEffect, useMemo, useState } from 'react'
import { errorMessage } from '../lib/errors'
import { api } from './client'
import type { Skill } from './types'

// One shared request per page load; cleared on failure so a remount can retry.
let skillsPromise: Promise<Skill[]> | null = null

function fetchSkillsOnce(): Promise<Skill[]> {
  if (!skillsPromise) {
    skillsPromise = api
      .getSkills()
      .then((response) => response.skills)
      .catch((cause: unknown) => {
        skillsPromise = null
        throw cause
      })
  }
  return skillsPromise
}

/** Loads the versioned skill graph once and shares it across components. */
export function useSkills(): {
  skills: Skill[]
  byId: Record<string, Skill>
  error: string | null
  loading: boolean
} {
  const [skills, setSkills] = useState<Skill[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    fetchSkillsOnce()
      .then((loaded) => {
        if (active) setSkills(loaded)
      })
      .catch((cause: unknown) => {
        if (active) setError(errorMessage(cause, 'Could not load skills.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const byId = useMemo(
    () => Object.fromEntries(skills.map((skill) => [skill.id, skill])),
    [skills],
  )

  return { skills, byId, error, loading }
}

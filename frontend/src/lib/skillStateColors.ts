import type { SkillState } from '../api/types'

export const skillStateColors: Record<SkillState, string> = {
  mastered: '#16a34a',
  gap: '#dc2626',
  probing: '#d97706',
  unknown: '#94a3b8',
}

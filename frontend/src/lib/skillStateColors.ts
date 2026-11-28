import type { GraphNodeState } from '../api/types'

export const skillStateColors: Record<GraphNodeState, string> = {
  mastered: '#16a34a',
  inferred_mastered: '#86efac',
  gap: '#dc2626',
  blocked: '#7c3aed',
  probing: '#d97706',
  assessed: '#2563eb',
  unknown: '#94a3b8',
}

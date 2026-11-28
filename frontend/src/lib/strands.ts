import type { SkillStateOut } from '../api/types'

/**
 * Strands by skill-ID prefix, in display order. `R` (ratio) has its own bar;
 * `G` and `D` have no active skills yet and always show "Not asked".
 */
export const STRANDS = ['N', 'F', 'R', 'A', 'G', 'D', 'P'] as const
export type StrandPrefix = (typeof STRANDS)[number]

export type StrandTotal = { prefix: StrandPrefix; right: number; total: number }

/** The strand of a skill ID (its first letter), or null if unknown. */
export function strandOf(skillId: string): StrandPrefix | null {
  const prefix = skillId.charAt(0).toUpperCase()
  return (STRANDS as readonly string[]).includes(prefix) ? (prefix as StrandPrefix) : null
}

/** Right and total answers summed per strand; every strand, in fixed order. */
export function strandTotals(states: SkillStateOut[]): StrandTotal[] {
  const totals = new Map<StrandPrefix, StrandTotal>(
    STRANDS.map((prefix) => [prefix, { prefix, right: 0, total: 0 }]),
  )
  for (const state of states) {
    const prefix = strandOf(state.skill_id)
    if (prefix === null) {
      console.warn('strandTotals: skill with unknown strand prefix', state.skill_id)
      continue
    }
    const total = Math.max(state.n_items, 0)
    const entry = totals.get(prefix)!
    entry.total += total
    entry.right += Math.min(Math.max(state.n_correct, 0), total)
  }
  return STRANDS.map((prefix) => totals.get(prefix)!)
}

import type { GraphNodeState } from '../api/types'

/**
 * One visual theme per skill state, shared by the graph, legend and heatmap.
 * Contrast (WCAG): `solid` ≥4.5:1 on white and with a white glyph, `solid` ≥3:1
 * on `tint`, `ink` ≥4.5:1 on `tint`. The glyph and dashed border are a second
 * cue, so red/green colour blindness does not hide the difference between
 * mastered and gap.
 */
export type StateTheme = {
  /** Border, legend swatch, heatmap cell. */
  solid: string
  /** Node background. */
  tint: string
  /** Text on `tint`. */
  ink: string
  /** Second cue besides colour. */
  glyph: string
  /** Dashed outline: not directly tested. */
  dashed: boolean
}

export const skillStateTheme: Record<GraphNodeState, StateTheme> = {
  unknown: { solid: '#64748b', tint: '#f8fafc', ink: '#334155', glyph: '', dashed: true },
  probing: { solid: '#b45309', tint: '#fef3c7', ink: '#78350f', glyph: '▶', dashed: false },
  assessed: { solid: '#0369a1', tint: '#e0f2fe', ink: '#0c4a6e', glyph: '•', dashed: false },
  mastered: { solid: '#15803d', tint: '#dcfce7', ink: '#14532d', glyph: '✓', dashed: false },
  inferred_mastered: {
    solid: '#0f766e',
    tint: '#ccfbf1',
    ink: '#134e4a',
    glyph: '≈',
    dashed: true,
  },
  gap: { solid: '#b91c1c', tint: '#fee2e2', ink: '#7f1d1d', glyph: '✗', dashed: false },
  blocked: { solid: '#6d28d9', tint: '#ede9fe', ink: '#4c1d95', glyph: '⊘', dashed: false },
}

/** Solid colour per state (kept for simple swatches). */
export const skillStateColors = Object.fromEntries(
  Object.entries(skillStateTheme).map(([state, theme]) => [state, theme.solid]),
) as Record<GraphNodeState, string>

/** States the student view sends (never reveals correctness). */
export const STUDENT_STATES: GraphNodeState[] = ['unknown', 'probing', 'assessed']

/** States a finished result can have (tutor result, heatmap, overview graph). */
export const TUTOR_STATES: GraphNodeState[] = [
  'unknown',
  'mastered',
  'inferred_mastered',
  'gap',
  'blocked',
]

/** All states. */
export const ALL_STATES: GraphNodeState[] = [
  'unknown',
  'probing',
  'assessed',
  'mastered',
  'inferred_mastered',
  'gap',
  'blocked',
]

/**
 * Accuracy colour stops at 0, 25, 50, 75 and 100 %: red → orange → yellow →
 * light green → green. Yellow and lime are low-contrast on the grey track, so
 * bars give the fill an outline and always show the "right / total" text.
 */
const ACCURACY_STOPS: { at: number; rgb: [number, number, number] }[] = [
  { at: 0, rgb: [0xdc, 0x26, 0x26] }, // red-600
  { at: 0.25, rgb: [0xea, 0x58, 0x0c] }, // orange-600
  { at: 0.5, rgb: [0xea, 0xb3, 0x08] }, // yellow-500
  { at: 0.75, rgb: [0x84, 0xcc, 0x16] }, // lime-500 (light green)
  { at: 1, rgb: [0x16, 0xa3, 0x4a] }, // green-600
]

/** Linear sRGB blend between the two stops around `ratio` (clamped to 0..1). */
export function accuracyColor(ratio: number): string {
  const r = Math.min(Math.max(Number.isFinite(ratio) ? ratio : 0, 0), 1)
  const segment = Math.min(Math.floor(r * 4), ACCURACY_STOPS.length - 2)
  const from = ACCURACY_STOPS[segment]
  const to = ACCURACY_STOPS[segment + 1]
  const t = (r - from.at) / (to.at - from.at)
  const channels = from.rgb.map((value, index) =>
    Math.round(value + (to.rgb[index] - value) * t),
  )
  return `rgb(${channels.join(', ')})`
}

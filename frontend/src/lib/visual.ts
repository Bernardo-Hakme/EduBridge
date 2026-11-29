import type { QuestionVisualSpec } from '../api/types'

const isInt = (value: unknown, min: number, max: number): value is number =>
  typeof value === 'number' &&
  Number.isInteger(value) &&
  value >= min &&
  value <= max

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value)

/** Narrows the backend's untyped `question.visual` to a known, drawable spec. */
export function parseVisual(visual: unknown): QuestionVisualSpec | null {
  if (!isRecord(visual)) return null
  switch (visual.type) {
    case 'dots':
      return isInt(visual.count, 1, 100)
        ? { type: 'dots', count: visual.count }
        : null
    case 'parts':
      return isInt(visual.total, 1, 24) && isInt(visual.shaded, 0, visual.total)
        ? { type: 'parts', total: visual.total, shaded: visual.shaded }
        : null
    case 'grid': {
      if (!isRecord(visual.points)) return null
      const points: Record<string, [number, number]> = {}
      for (const [label, point] of Object.entries(visual.points)) {
        if (
          !Array.isArray(point) ||
          !isInt(point[0], 0, 20) ||
          !isInt(point[1], 0, 20)
        ) {
          return null
        }
        points[label] = [point[0], point[1]]
      }
      return Object.keys(points).length > 0 ? { type: 'grid', points } : null
    }
    case 'bar_chart': {
      if (!isRecord(visual.data)) return null
      const data: Record<string, number> = {}
      for (const [label, value] of Object.entries(visual.data)) {
        if (!isInt(value, 0, 1000)) return null
        data[label] = value
      }
      return Object.keys(data).length > 0 ? { type: 'bar_chart', data } : null
    }
    case 'shapes': {
      const options = visual.options
      return Array.isArray(options) &&
        options.length > 0 &&
        options.every((option) => typeof option === 'string')
        ? { type: 'shapes', options: options as string[] }
        : null
    }
    default:
      return null
  }
}

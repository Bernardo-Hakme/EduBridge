import { useId } from 'react'
import type {
  BarChartVisual,
  DotsVisual,
  GridVisual,
  PartsVisual,
  ShapesVisual,
} from '../api/types'
import { useI18n } from '../i18n/useI18n'
import { parseVisual } from '../lib/visual'

const INK = '#334155'
const FILL = '#2563eb'

/**
 * Draws the picture a question needs (`question.visual`). Labels describe the
 * picture without giving away the answer (no counts, no shaded totals).
 */
export function QuestionVisual({
  visual,
}: {
  /** Untyped payload from the API; unknown or malformed ones show a notice. */
  visual: Record<string, unknown> | null | undefined
}) {
  const { t } = useI18n()
  if (!visual) return null
  const spec = parseVisual(visual)
  if (!spec) {
    return (
      <p className="mb-4 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
        {t('visual.unavailable')}
      </p>
    )
  }
  return (
    <figure className="mb-5 flex justify-center rounded-xl bg-slate-50 p-4">
      {spec.type === 'dots' && <Dots label={t('visual.dots')} spec={spec} />}
      {spec.type === 'parts' && <Parts label={t('visual.parts')} spec={spec} />}
      {spec.type === 'grid' && <Grid label={t('visual.grid')} spec={spec} />}
      {spec.type === 'bar_chart' && <BarChart label={t('visual.barChart')} spec={spec} />}
      {spec.type === 'shapes' && <Shapes label={t('visual.shapes')} spec={spec} />}
    </figure>
  )
}

/** Dots in rows of five, so they can be counted one by one. */
function Dots({ spec, label }: { spec: DotsVisual; label: string }) {
  const perRow = 5
  const cell = 44
  const rows = Math.ceil(spec.count / perRow)
  const width = Math.min(spec.count, perRow) * cell
  const height = rows * cell
  return (
    <svg
      className="w-full max-w-xs"
      role="img"
      aria-label={label}
      viewBox={`0 0 ${width} ${height}`}
      style={{ maxHeight: 220 }}
    >
      {Array.from({ length: spec.count }, (_, index) => (
        <circle
          key={index}
          cx={(index % perRow) * cell + cell / 2}
          cy={Math.floor(index / perRow) * cell + cell / 2}
          r={14}
          fill={FILL}
        />
      ))}
    </svg>
  )
}

/** A bar of equal parts; shaded parts are filled and hatched (not colour alone). */
function Parts({ spec, label }: { spec: PartsVisual; label: string }) {
  const patternId = useId()
  const width = 320
  const height = 90
  const part = width / spec.total
  return (
    <svg
      className="w-full max-w-sm"
      role="img"
      aria-label={label}
      viewBox={`-2 -2 ${width + 4} ${height + 4}`}
    >
      <defs>
        <pattern
          height={10}
          id={patternId}
          patternTransform="rotate(45)"
          patternUnits="userSpaceOnUse"
          width={10}
        >
          <rect fill="#93c5fd" height={10} width={10} />
          <line stroke="#1d4ed8" strokeWidth={4} x1={0} x2={0} y1={0} y2={10} />
        </pattern>
      </defs>
      {Array.from({ length: spec.total }, (_, index) => (
        <rect
          key={index}
          fill={index < spec.shaded ? `url(#${patternId})` : '#ffffff'}
          height={height}
          stroke={INK}
          strokeWidth={3}
          width={part}
          x={index * part}
          y={0}
        />
      ))}
    </svg>
  )
}

/** Coordinate grid with labelled points; x across, y up. */
function Grid({ spec, label }: { spec: GridVisual; label: string }) {
  const entries = Object.entries(spec.points)
  const max = Math.max(5, ...entries.flatMap(([, [x, y]]) => [x, y])) + 1
  const cell = 36
  const margin = 30
  const size = max * cell
  const px = (x: number) => margin + x * cell
  const py = (y: number) => margin + size - y * cell
  const ticks = Array.from({ length: max + 1 }, (_, value) => value)
  return (
    <svg
      className="w-full max-w-sm"
      role="img"
      aria-label={label}
      viewBox={`0 0 ${size + margin * 2} ${size + margin * 2}`}
    >
      {ticks.map((value) => (
        <g key={value}>
          <line stroke="#e2e8f0" x1={px(value)} x2={px(value)} y1={py(0)} y2={py(max)} />
          <line stroke="#e2e8f0" x1={px(0)} x2={px(max)} y1={py(value)} y2={py(value)} />
          <text fill={INK} fontSize={12} textAnchor="middle" x={px(value)} y={py(0) + 18}>
            {value}
          </text>
          {value > 0 && (
            <text fill={INK} fontSize={12} textAnchor="end" x={px(0) - 8} y={py(value) + 4}>
              {value}
            </text>
          )}
        </g>
      ))}
      <line stroke={INK} strokeWidth={2} x1={px(0)} x2={px(max)} y1={py(0)} y2={py(0)} />
      <line stroke={INK} strokeWidth={2} x1={px(0)} x2={px(0)} y1={py(0)} y2={py(max)} />
      {entries.map(([label, [x, y]]) => (
        <g key={label}>
          <circle cx={px(x)} cy={py(y)} fill={FILL} r={6} />
          <text fill="#0f172a" fontSize={16} fontWeight={700} x={px(x) + 9} y={py(y) - 8}>
            {label}
          </text>
        </g>
      ))}
    </svg>
  )
}

/** Vertical bar chart with a y-axis scale and no value labels (reading them is the task). */
function BarChart({ spec, label }: { spec: BarChartVisual; label: string }) {
  const entries = Object.entries(spec.data)
  const maxValue = Math.max(1, ...entries.map(([, value]) => value))
  const step = maxValue <= 12 ? 1 : Math.ceil(maxValue / 10)
  const top = Math.ceil(maxValue / step) * step
  const plotHeight = 200
  const bar = 56
  const gap = 28
  const left = 36
  const bottom = 28
  const width = left + entries.length * (bar + gap) + gap
  const height = plotHeight + bottom + 12
  const y = (value: number) => 12 + plotHeight - (value / top) * plotHeight
  const gridValues = Array.from({ length: top / step + 1 }, (_, index) => index * step)
  return (
    <svg
      className="w-full max-w-md"
      role="img"
      aria-label={label}
      viewBox={`0 0 ${width} ${height}`}
    >
      {gridValues.map((value) => (
        <g key={value}>
          <line stroke="#e2e8f0" x1={left} x2={width} y1={y(value)} y2={y(value)} />
          <text fill={INK} fontSize={12} textAnchor="end" x={left - 6} y={y(value) + 4}>
            {value}
          </text>
        </g>
      ))}
      {entries.map(([label, value], index) => {
        const x = left + gap + index * (bar + gap)
        return (
          <g key={label}>
            <rect fill={FILL} height={y(0) - y(value)} width={bar} x={x} y={y(value)} />
            <text fill={INK} fontSize={13} textAnchor="middle" x={x + bar / 2} y={y(0) + 18}>
              {label}
            </text>
          </g>
        )
      })}
      <line stroke={INK} strokeWidth={2} x1={left} x2={width} y1={y(0)} y2={y(0)} />
      <line stroke={INK} strokeWidth={2} x1={left} x2={left} y1={y(0)} y2={12} />
    </svg>
  )
}

/** Shape outlines in payload order, numbered; option texts name them. */
function Shapes({ spec, label }: { spec: ShapesVisual; label: string }) {
  const cell = 110
  return (
    <svg
      className="w-full max-w-md"
      role="img"
      aria-label={label}
      viewBox={`0 0 ${spec.options.length * cell} ${cell + 24}`}
    >
      {spec.options.map((shape, index) => (
        <g key={`${shape}-${index}`} transform={`translate(${index * cell}, 0)`}>
          <ShapeOutline shape={shape} />
          <text fill={INK} fontSize={14} fontWeight={700} textAnchor="middle" x={cell / 2} y={cell + 18}>
            ({index + 1})
          </text>
        </g>
      ))}
    </svg>
  )
}

function ShapeOutline({ shape }: { shape: string }) {
  const style = { fill: '#dbeafe', stroke: INK, strokeWidth: 3 }
  switch (shape) {
    case 'triangle':
      return <polygon points="55,15 95,95 15,95" {...style} />
    case 'triangle_rotated':
      return <polygon points="20,25 95,45 40,95" {...style} />
    case 'trapezoid':
      return <polygon points="35,30 75,30 98,90 12,90" {...style} />
    case 'circle':
      return <circle cx={55} cy={58} r={40} {...style} />
    case 'square':
      return <rect height={76} width={76} x={17} y={20} {...style} />
    case 'rectangle':
      return <rect height={56} width={90} x={10} y={30} {...style} />
    default:
      return (
        <text fill={INK} fontSize={40} textAnchor="middle" x={55} y={70}>
          ?
        </text>
      )
  }
}

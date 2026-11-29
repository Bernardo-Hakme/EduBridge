import { BaseEdge, type Edge, type EdgeProps } from '@xyflow/react'
import type { Point } from '../lib/skillLayout'

export type DagreEdgeData = {
  points: Point[]
  /** ID of an SVG <marker> for the arrowhead (CSS may swap it on hover). */
  markerId?: string
}
export type DagreEdgeType = Edge<DagreEdgeData, 'dagre'>

const CORNER = 18

/** Path through dagre's routed points, with rounded bends. */
function roundedPath(points: Point[]): string {
  if (points.length === 0) return ''
  let path = `M ${points[0].x} ${points[0].y}`
  for (let index = 1; index < points.length - 1; index++) {
    const previous = points[index - 1]
    const current = points[index]
    const next = points[index + 1]
    const inLength = Math.hypot(current.x - previous.x, current.y - previous.y)
    const outLength = Math.hypot(next.x - current.x, next.y - current.y)
    const radius = Math.min(CORNER, inLength / 2, outLength / 2)
    const before = {
      x: current.x - ((current.x - previous.x) / (inLength || 1)) * radius,
      y: current.y - ((current.y - previous.y) / (inLength || 1)) * radius,
    }
    const after = {
      x: current.x + ((next.x - current.x) / (outLength || 1)) * radius,
      y: current.y + ((next.y - current.y) / (outLength || 1)) * radius,
    }
    path += ` L ${before.x} ${before.y} Q ${current.x} ${current.y} ${after.x} ${after.y}`
  }
  const last = points[points.length - 1]
  return `${path} L ${last.x} ${last.y}`
}

/**
 * Draws a prerequisite edge along dagre's own route, so long edges pass
 * between nodes instead of through them. Falls back to a straight line.
 */
export function DagreEdge({
  id,
  data,
  sourceX,
  sourceY,
  targetX,
  targetY,
  style,
}: EdgeProps<DagreEdgeType>) {
  const points =
    data?.points && data.points.length >= 2
      ? data.points
      : [
          { x: sourceX, y: sourceY },
          { x: targetX, y: targetY },
        ]
  const markerEnd = data?.markerId ? `url(#${data.markerId})` : undefined
  return <BaseEdge id={id} markerEnd={markerEnd} path={roundedPath(points)} style={style} />
}

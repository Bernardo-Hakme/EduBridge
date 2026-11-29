import dagre from 'dagre'
import type { Skill } from '../api/types'

export const NODE_WIDTH = 200
export const NODE_HEIGHT = 76

/** Spacing in px: generous gaps so edges have room to route between nodes. */
export const SPACING = {
  nodesep: 48,
  ranksep: 96,
  edgesep: 24,
  marginx: 32,
  marginy: 32,
}

export type Point = { x: number; y: number }

export type LaidOutEdge = {
  /** `${prerequisite}-${skill}`: one edge per prerequisite, never added or merged. */
  id: string
  source: string
  target: string
  /** dagre's routed polyline (long edges bend around intermediate ranks). */
  points: Point[]
}

export type SkillLayout = {
  /** Top-left corner of each node. */
  positions: Record<string, Point>
  edges: LaidOutEdge[]
  width: number
  height: number
  /** Prerequisites that point at skills not in the list (should be empty). */
  dropped: string[]
}

/**
 * Hierarchical top-to-bottom layout of the skill DAG: prerequisites above the
 * skills that need them. Pure, so it can be checked outside React.
 */
export function layoutSkillGraph(
  skills: Skill[],
  ranker: 'network-simplex' | 'tight-tree' | 'longest-path' = 'longest-path',
  spacing: Partial<typeof SPACING> = {},
): SkillLayout {
  const graph = new dagre.graphlib.Graph()
  graph.setDefaultEdgeLabel(() => ({}))
  graph.setGraph({
    rankdir: 'TB',
    ranker,
    ...SPACING,
    ...spacing,
  })

  const known = new Set(skills.map((skill) => skill.id))
  const dropped: string[] = []
  skills.forEach((skill) =>
    graph.setNode(skill.id, { width: NODE_WIDTH, height: NODE_HEIGHT }),
  )
  skills.forEach((skill) =>
    skill.prerequisites.forEach((prerequisite) => {
      if (known.has(prerequisite)) graph.setEdge(prerequisite, skill.id)
      else dropped.push(`${prerequisite}-${skill.id}`)
    }),
  )
  dagre.layout(graph)

  const positions: Record<string, Point> = {}
  skills.forEach((skill) => {
    const node = graph.node(skill.id)
    positions[skill.id] = { x: node.x - NODE_WIDTH / 2, y: node.y - NODE_HEIGHT / 2 }
  })

  const edges: LaidOutEdge[] = skills.flatMap((skill) =>
    skill.prerequisites
      .filter((prerequisite) => known.has(prerequisite))
      .map((prerequisite) => ({
        id: `${prerequisite}-${skill.id}`,
        source: prerequisite,
        target: skill.id,
        points: graph.edge(prerequisite, skill.id).points.map(({ x, y }) => ({ x, y })),
      })),
  )

  const { width = 0, height = 0 } = graph.graph()
  return { positions, edges, width, height, dropped }
}

import { useMemo } from 'react'
import dagre from 'dagre'
import {
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import type { Skill, SkillState } from '../api/types'
import { useSkills } from '../api/useSkills'
import { skillStateColors } from '../lib/skillStateColors'

const NODE_WIDTH = 180
const NODE_HEIGHT = 64
const MINIMAP_THRESHOLD = 12

function layoutSkills(skills: Skill[], states: Record<string, SkillState>) {
  const graph = new dagre.graphlib.Graph()
  graph.setDefaultEdgeLabel(() => ({}))
  graph.setGraph({ rankdir: 'LR', nodesep: 20, ranksep: 60 })

  skills.forEach((skill) =>
    graph.setNode(skill.id, { width: NODE_WIDTH, height: NODE_HEIGHT }),
  )
  skills.forEach((skill) =>
    skill.prerequisites.forEach((prerequisite) =>
      graph.setEdge(prerequisite, skill.id),
    ),
  )
  dagre.layout(graph)

  const nodes: Node[] = skills.map((skill) => {
    const position = graph.node(skill.id)
    // Unexpected state strings from the API fall back to "unknown".
    const state: SkillState =
      states[skill.id] in skillStateColors ? states[skill.id] : 'unknown'
    return {
      id: skill.id,
      position: {
        x: position.x - NODE_WIDTH / 2,
        y: position.y - NODE_HEIGHT / 2,
      },
      data: { label: skill.name },
      style: {
        width: NODE_WIDTH,
        minHeight: NODE_HEIGHT,
        border: `2px solid ${skillStateColors[state]}`,
        borderRadius: 12,
        background: '#ffffff',
        color: '#172554',
        fontWeight: 600,
        padding: 12,
        whiteSpace: 'normal',
      },
    }
  })

  const edges: Edge[] = skills.flatMap((skill) =>
    skill.prerequisites.map((prerequisite) => ({
      id: `${prerequisite}-${skill.id}`,
      source: prerequisite,
      target: skill.id,
      animated: states[skill.id] === 'probing',
      markerEnd: { type: MarkerType.ArrowClosed, color: '#94a3b8' },
      style: { stroke: '#94a3b8', strokeWidth: 2 },
    })),
  )

  return { nodes, edges }
}

/** Visualizes the versioned skill DAG, colored by diagnostic state, with a legend. */
export function SkillGraph({
  graphState = {},
  height = 460,
}: {
  /** Latest backend state for each skill, such as a diagnostic answer response. */
  graphState?: Record<string, SkillState>
  /** Canvas height in pixels. */
  height?: number
}) {
  const { skills, error, loading } = useSkills()

  const { nodes, edges } = useMemo(
    () => layoutSkills(skills, graphState),
    [skills, graphState],
  )

  if (error) {
    return (
      <p role="alert" className="rounded-xl bg-red-50 p-4 text-red-800">
        {error}
      </p>
    )
  }
  if (loading) {
    return <p className="p-4 text-slate-500">Loading skill graph…</p>
  }
  if (skills.length === 0) {
    return <p className="p-4 text-slate-500">No skills defined yet.</p>
  }

  return (
    <div className="space-y-2">
      <ul className="flex flex-wrap gap-4 text-sm text-slate-600">
        {(Object.keys(skillStateColors) as SkillState[]).map((state) => (
          <li className="flex items-center gap-2" key={state}>
            <span
              className="inline-block h-3 w-3 rounded-full"
              style={{ backgroundColor: skillStateColors[state] }}
            />
            {state}
          </li>
        ))}
      </ul>
      <div
        className="overflow-hidden rounded-2xl border border-slate-200 bg-white"
        style={{ height }}
      >
        <ReactFlow
          key={skills.length}
          nodes={nodes}
          edges={edges}
          nodesDraggable={false}
          nodesConnectable={false}
          minZoom={0.2}
          fitView
          fitViewOptions={{ padding: 0.2 }}
        >
          <Background color="#e2e8f0" />
          <Controls showInteractive={false} />
          {skills.length > MINIMAP_THRESHOLD && <MiniMap pannable zoomable />}
        </ReactFlow>
      </div>
    </div>
  )
}

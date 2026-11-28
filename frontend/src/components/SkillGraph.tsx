import { useEffect, useMemo, useState } from 'react'
import dagre from 'dagre'
import {
  Background,
  Controls,
  ReactFlow,
  type Edge,
  type Node,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { api } from '../api/client'
import type { Skill, SkillState } from '../api/types'
import { skillStateColors } from '../lib/skillStateColors'

const NODE_WIDTH = 210
const NODE_HEIGHT = 64

function layoutSkills(skills: Skill[], states: Record<string, SkillState>) {
  const graph = new dagre.graphlib.Graph()
  graph.setDefaultEdgeLabel(() => ({}))
  graph.setGraph({ rankdir: 'LR', nodesep: 35, ranksep: 85 })

  skills.forEach((skill) => graph.setNode(skill.id, { width: NODE_WIDTH, height: NODE_HEIGHT }))
  skills.forEach((skill) =>
    skill.prerequisites.forEach((prerequisite) =>
      graph.setEdge(prerequisite, skill.id),
    ),
  )
  dagre.layout(graph)

  const nodes: Node[] = skills.map((skill) => {
    const position = graph.node(skill.id)
    const state = states[skill.id] ?? 'unknown'
    return {
      id: skill.id,
      position: {
        x: position.x - NODE_WIDTH / 2,
        y: position.y - NODE_HEIGHT / 2,
      },
      data: { label: skill.name },
      style: {
        width: NODE_WIDTH,
        border: `2px solid ${skillStateColors[state]}`,
        borderRadius: 12,
        background: '#ffffff',
        color: '#172554',
        fontWeight: 600,
        padding: 14,
      },
    }
  })

  const edges: Edge[] = skills.flatMap((skill) =>
    skill.prerequisites.map((prerequisite) => ({
      id: `${prerequisite}-${skill.id}`,
      source: prerequisite,
      target: skill.id,
      animated: states[skill.id] === 'probing',
      style: { stroke: '#94a3b8', strokeWidth: 2 },
    })),
  )

  return { nodes, edges }
}

/** Fetches the versioned skill DAG and visualizes its state with dagre layout. */
export function SkillGraph({
  graphState = {},
}: {
  /** Latest backend state for each skill, such as a diagnostic answer response. */
  graphState?: Record<string, SkillState>
}) {
  const [skills, setSkills] = useState<Skill[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .getSkills()
      .then((response) => setSkills(response.skills))
      .catch((cause: unknown) =>
        setError(cause instanceof Error ? cause.message : 'Could not load skills.'),
      )
  }, [])

  const { nodes, edges } = useMemo(
    () => layoutSkills(skills, graphState),
    [skills, graphState],
  )

  if (error) {
    return <p className="rounded-xl bg-red-50 p-4 text-red-800">{error}</p>
  }
  if (skills.length === 0) {
    return <p className="p-4 text-slate-500">Loading placeholder skill graph…</p>
  }

  return (
    <div className="h-[460px] overflow-hidden rounded-2xl border border-slate-200 bg-white">
      <ReactFlow nodes={nodes} edges={edges} fitView fitViewOptions={{ padding: 0.2 }}>
        <Background color="#e2e8f0" />
        <Controls />
      </ReactFlow>
    </div>
  )
}

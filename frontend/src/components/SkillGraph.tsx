import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react'
import {
  Background,
  Controls,
  ReactFlow,
  type CoordinateExtent,
  type Node,
  type NodeMouseHandler,
  type ReactFlowInstance,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { api } from '../api/client'
import type { GraphNodeState, SkillsResponse } from '../api/types'
import { useI18n } from '../i18n/useI18n'
import type { UiLang } from '../lib/i18n'
import { layoutSkillGraph, NODE_HEIGHT, NODE_WIDTH } from '../lib/skillLayout'
import { skillStateTheme } from '../lib/skillStateColors'
import { DagreEdge, type DagreEdgeType } from './DagreEdge'
import { MachineTranslationBadge } from './MachineTranslationBadge'

/** Stable reference (React Flow warns when edgeTypes changes identity). */
const EDGE_TYPES = { dagre: DagreEdge }
/** States drawn with a thicker border. */
const EMPHASIZED: GraphNodeState[] = ['probing', 'gap', 'blocked']
const EDGE_COLOR = '#94a3b8'
const EDGE_HIGHLIGHT = '#334155'
/** A number would mean pixels in this React Flow version; use a percentage. */
const FIT_OPTIONS = { padding: '5%' as const }
/** Grace before un-highlighting, so a node-to-node move never paints "nothing hovered". */
const LEAVE_DELAY_MS = 40

/** Class marking a node or edge as related to skill `id` (itself or a direct neighbour). */
const relClass = (id: string) => `sg-rel-${id}`

/**
 * Fetches the versioned skill DAG and draws it as a top-to-bottom tree.
 *
 * Hover highlighting never touches React state: nodes and edges carry
 * `sg-rel-*` classes, per-skill rules are generated once, and hovering only
 * sets `data-focus` on the box. A hover is an attribute change, not a
 * re-render of 59 elements.
 */
export function SkillGraph({
  graphState = {},
  lang,
  height,
}: {
  /** Latest backend state for each skill, such as a diagnostic answer response. */
  graphState?: Record<string, GraphNodeState>
  /** Language for skill names; sent as `?lang=`. */
  lang?: UiLang
  /** Fixed box height in px; by default the box follows the layout's aspect ratio. */
  height?: number
}) {
  const { t } = useI18n()
  const [response, setResponse] = useState<SkillsResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const box = useRef<HTMLDivElement>(null)
  const flow = useRef<ReactFlowInstance<Node, DagreEdgeType> | null>(null)
  const leaveTimer = useRef<number | undefined>(undefined)
  // Instance-scoped IDs, safe inside CSS selectors and url(#…).
  const uid = `sg${useId().replace(/[^a-zA-Z0-9]/g, '')}`
  const arrowId = `${uid}-arrow`
  const strongArrowId = `${uid}-arrow-strong`

  // `fitView` runs once on mount; the box sizes itself from the layout's aspect
  // ratio, so fit again whenever the box changes size.
  useEffect(() => {
    const element = box.current
    if (!element) return
    const observer = new ResizeObserver(() => {
      void flow.current?.fitView(FIT_OPTIONS)
    })
    observer.observe(element)
    return () => observer.disconnect()
  }, [response])

  useEffect(() => {
    let active = true
    api
      .getSkills({ lang })
      .then((data) => {
        if (active) setResponse(data)
      })
      .catch((cause: unknown) => {
        // Empty string = no server message; rendered as the translated fallback.
        if (active) setError(cause instanceof Error ? cause.message : '')
      })
    return () => {
      active = false
    }
  }, [lang])

  useEffect(() => () => window.clearTimeout(leaveTimer.current), [])

  const skills = useMemo(() => response?.skills ?? [], [response])
  const layout = useMemo(() => {
    const result = layoutSkillGraph(skills)
    if (result.dropped.length > 0) {
      console.warn('SkillGraph: prerequisites missing from the skill list', result.dropped)
    }
    return result
  }, [skills])

  /** Per skill: its own rel class plus one per direct neighbour. Computed once per layout. */
  const nodeRelClasses = useMemo(() => {
    const related = new Map<string, Set<string>>(
      skills.map((skill) => [skill.id, new Set([skill.id])]),
    )
    for (const edge of layout.edges) {
      related.get(edge.source)?.add(edge.target)
      related.get(edge.target)?.add(edge.source)
    }
    return new Map(
      [...related].map(([id, ids]) => [id, [...ids].map(relClass).join(' ')]),
    )
  }, [skills, layout])

  // Not rebuilt on hover: deps are content, layout, state and language only.
  const nodes = useMemo<Node[]>(
    () =>
      skills.map((skill) => {
        const state = graphState[skill.id] ?? 'unknown'
        const theme = skillStateTheme[state]
        const label = t(`state.${state}`)
        const borderWidth = EMPHASIZED.includes(state) ? 3 : 2
        return {
          id: skill.id,
          position: layout.positions[skill.id],
          className: `sg-node ${nodeRelClasses.get(skill.id) ?? relClass(skill.id)}`,
          data: {
            label: (
              <div className="text-left" title={`${skill.name} · ${label}`}>
                <div className="flex items-center justify-between gap-2 text-[12px] font-bold">
                  <span>
                    {skill.id}
                    {skill.translation === 'machine' && (
                      <span aria-label={t('graph.machineMark')} className="ml-1 text-amber-700">
                        ⚠
                      </span>
                    )}
                  </span>
                  <span className="truncate">
                    {theme.glyph && <span aria-hidden="true">{theme.glyph} </span>}
                    {label}
                  </span>
                </div>
                <div className="mt-1 line-clamp-2 text-[13px] leading-tight">{skill.name}</div>
              </div>
            ),
          },
          style: {
            width: NODE_WIDTH,
            height: NODE_HEIGHT,
            border: `${borderWidth}px ${theme.dashed ? 'dashed' : 'solid'} ${theme.solid}`,
            borderRadius: 12,
            background: theme.tint,
            color: theme.ink,
            fontWeight: 600,
            padding: '8px 10px',
          },
        }
      }),
    [skills, layout, graphState, nodeRelClasses, t],
  )

  // Stroke, width and arrowhead come from CSS (below), so hover can restyle them.
  const edges = useMemo<DagreEdgeType[]>(
    () =>
      layout.edges.map((edge) => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        type: 'dagre',
        className: `sg-edge ${relClass(edge.source)} ${relClass(edge.target)}`,
        data: { points: edge.points, markerId: arrowId },
        animated: graphState[edge.target] === 'probing',
      })),
    [layout, graphState, arrowId],
  )

  /**
   * One rule set per skill, generated once per skill list. Hovering only sets
   * `data-focus` on the box, which Chrome invalidates narrowly; rewriting a
   * stylesheet on every hover forced a full style recalc plus a layout pass.
   */
  const focusCss = useMemo(() => {
    const scope = `[data-sg="${uid}"]`
    return skills
      .map((skill) => {
        const focus = `${scope}[data-focus="${CSS.escape(skill.id)}"]`
        const rel = CSS.escape(relClass(skill.id))
        return `${focus} .react-flow__node.sg-node:not(.${rel}) { opacity: .45 }
${focus} .react-flow__edge.sg-edge:not(.${rel}) { opacity: .15 }
${focus} .react-flow__edge.sg-edge.${rel} .react-flow__edge-path { stroke: ${EDGE_HIGHLIGHT}; stroke-width: 2.5; marker-end: url(#${strongArrowId}) }`
      })
      .join('\n')
  }, [skills, uid, strongArrowId])

  const translateExtent = useMemo<CoordinateExtent>(
    () => [
      [-0.25 * layout.width, -0.25 * layout.height],
      [1.25 * layout.width, 1.25 * layout.height],
    ],
    [layout],
  )

  const onNodeMouseEnter = useCallback<NodeMouseHandler>(
    (_, node) => {
      window.clearTimeout(leaveTimer.current)
      if (box.current) box.current.dataset.focus = node.id
    },
    [],
  )

  const onNodeMouseLeave = useCallback<NodeMouseHandler>(() => {
    window.clearTimeout(leaveTimer.current)
    leaveTimer.current = window.setTimeout(() => {
      if (box.current) delete box.current.dataset.focus
    }, LEAVE_DELAY_MS)
  }, [])

  const onInit = useCallback((instance: ReactFlowInstance<Node, DagreEdgeType>) => {
    flow.current = instance
  }, [])

  if (error !== null) {
    return (
      <p className="rounded-xl bg-red-50 p-4 text-red-800">{error || t('graph.loadError')}</p>
    )
  }
  if (!response) {
    return <p className="p-4 text-slate-500">{t('graph.loading')}</p>
  }

  const machine = skills.some((skill) => skill.translation === 'machine')
  const boxStyle: React.CSSProperties = height
    ? { height }
    : {
        aspectRatio: `${Math.max(layout.width, 1)} / ${Math.max(layout.height, 1)}`,
        maxHeight: '85vh',
        minHeight: 420,
      }
  const scope = `[data-sg="${uid}"]`
  return (
    <div className="space-y-2">
      {machine && <MachineTranslationBadge lang={response.lang} translation="machine" />}
      <style>{`
${scope} .sg-node, ${scope} .sg-edge { transition: opacity 120ms ease }
${scope} .sg-edge .react-flow__edge-path {
  stroke: ${EDGE_COLOR}; stroke-width: 1.5; marker-end: url(#${arrowId});
}
${focusCss}`}</style>
      <svg aria-hidden="true" height={0} style={{ position: 'absolute' }} width={0}>
        <defs>
          {[
            [arrowId, EDGE_COLOR],
            [strongArrowId, EDGE_HIGHLIGHT],
          ].map(([markerId, color]) => (
            <marker
              id={markerId}
              key={markerId}
              markerHeight={12}
              markerUnits="userSpaceOnUse"
              markerWidth={12}
              orient="auto-start-reverse"
              refX={10}
              refY={5}
              viewBox="0 0 10 10"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill={color} />
            </marker>
          ))}
        </defs>
      </svg>
      <div
        className="w-full overflow-hidden rounded-2xl border border-slate-200 bg-white"
        data-sg={uid}
        ref={box}
        style={boxStyle}
      >
        <ReactFlow
          edgeTypes={EDGE_TYPES}
          edges={edges}
          elementsSelectable={false}
          fitView
          fitViewOptions={FIT_OPTIONS}
          maxZoom={2}
          minZoom={0.2}
          nodes={nodes}
          nodesConnectable={false}
          nodesDraggable={false}
          onInit={onInit}
          onNodeMouseEnter={onNodeMouseEnter}
          onNodeMouseLeave={onNodeMouseLeave}
          panOnDrag
          panOnScroll={false}
          translateExtent={translateExtent}
          zoomOnDoubleClick={false}
          zoomOnPinch
          zoomOnScroll
        >
          <Background color="#e2e8f0" />
          {/* Top-left is empty in this layout (roots sit top-centre). */}
          <Controls position="top-left" showInteractive={false} />
        </ReactFlow>
      </div>
      <p className="text-xs text-slate-500">{t('graph.zoomHint')}</p>
    </div>
  )
}

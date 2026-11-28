import type { GraphNodeState } from '../api/types'
import { useI18n } from '../i18n/useI18n'
import { skillStateTheme } from '../lib/skillStateColors'

/** Colour key for the skill graph and heatmap states (same theme, glyph and outline). */
export function StateLegend({
  states,
}: {
  /** States to explain, in display order. */
  states: GraphNodeState[]
}) {
  const { t } = useI18n()
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1.5 text-sm text-slate-700">
      {states.map((state) => {
        const theme = skillStateTheme[state]
        return (
          <li className="flex items-center gap-1.5" key={state}>
            <span
              aria-hidden="true"
              className="inline-flex h-4 w-4 items-center justify-center rounded text-[10px] font-bold text-white"
              style={{
                backgroundColor: theme.solid,
                outline: theme.dashed ? `1.5px dashed ${theme.solid}` : undefined,
                outlineOffset: theme.dashed ? 1.5 : undefined,
              }}
            >
              {theme.glyph}
            </span>
            {t(`state.${state}`)}
          </li>
        )
      })}
    </ul>
  )
}

import { SHOW_MOCK_BADGE } from '../lib/flags'

/** Small label marking screens that still show backend mock data. */
export function MockBadge() {
  if (!SHOW_MOCK_BADGE) return null
  return (
    <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold uppercase text-amber-800">
      Mock data
    </span>
  )
}

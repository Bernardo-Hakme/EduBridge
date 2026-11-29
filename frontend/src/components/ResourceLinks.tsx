import type { Resource } from '../api/types'
import { useI18n } from '../i18n/useI18n'

/** Returns the URL only if it is an absolute http(s) link. */
function safeUrl(url: string | null): URL | null {
  if (!url) return null
  try {
    const parsed = new URL(url)
    return parsed.protocol === 'https:' || parsed.protocol === 'http:' ? parsed : null
  } catch {
    return null
  }
}

/**
 * Practice-resource entry points for one plan step. The API only serves
 * resources a person has verified (backend/data/resources.json); none are yet,
 * so the empty state is a placeholder slot where curated links (for example
 * Khan Academy) appear once verified. Never hard-code URLs here.
 */
export function ResourceLinks({
  skillId,
  skillName,
  resources,
}: {
  /** Skill the resources practise. */
  skillId: string
  /** Display name used in the placeholder. */
  skillName: string
  /** `PlanStep.resources` from the tutor result. */
  resources: Resource[]
}) {
  const { t } = useI18n()
  if (resources.length === 0) {
    return (
      <div className="mt-3 rounded-lg border-2 border-dashed border-slate-300 px-4 py-3 text-sm text-slate-500">
        <p className="font-semibold text-slate-600">
          {t('resources.placeholderTitle', { name: skillName, id: skillId })}
        </p>
        <p>{t('resources.placeholderBody')}</p>
      </div>
    )
  }
  return (
    <ul className="mt-3 grid gap-2 sm:grid-cols-2">
      {resources.map((resource, index) => {
        const url = safeUrl(resource.url)
        const title = resource.title ?? url?.hostname ?? t('resources.fallbackTitle')
        const meta = [resource.format, resource.level, resource.language, resource.license]
          .filter(Boolean)
          .join(' · ')
        const body = (
          <>
            <span className="flex items-center gap-1 font-semibold">
              {title}
              {url && (
                <>
                  <span aria-hidden="true">↗</span>
                  <span className="sr-only">{t('resources.newTab')}</span>
                </>
              )}
            </span>
            {url && <span className="block text-xs text-slate-500">{url.hostname}</span>}
            {meta && <span className="block text-xs text-slate-500">{meta}</span>}
            {!url && <span className="block text-xs text-slate-500">{t('resources.linkPending')}</span>}
          </>
        )
        return (
          <li key={resource.url ?? `${skillId}-${index}`}>
            {url ? (
              <a
                className="block rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-blue-900 transition hover:border-blue-400 hover:bg-blue-100"
                href={url.href}
                rel="noopener noreferrer"
                target="_blank"
              >
                {body}
              </a>
            ) : (
              <div className="rounded-lg border border-slate-200 px-4 py-3 text-slate-700">
                {body}
              </div>
            )}
          </li>
        )
      })}
    </ul>
  )
}

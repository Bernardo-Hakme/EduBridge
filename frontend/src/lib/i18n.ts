/**
 * UI languages and age bands offered on the test page.
 *
 * Arabic is deliberately absent: it needs right-to-left layout first
 * (see docs/CONTENT_GUIDE.md).
 */
export type UiLang = 'en' | 'de' | 'uk'

export const UI_LANGUAGES: { code: UiLang; label: string }[] = [
  { code: 'en', label: 'English' },
  { code: 'de', label: 'Deutsch' },
  { code: 'uk', label: 'Українська' },
]

export function isUiLang(value: string | null | undefined): value is UiLang {
  return UI_LANGUAGES.some((language) => language.code === value)
}

/** Age bands from docs/CONTENT_GUIDE.md. The diagnostic places by skill, never by age. */
export const AGE_BANDS: {
  band: number
  ages: string
  years: string
  /** Bands 4-5 have no active skills yet (docs/ADAPTIVE_ENGINE.md). */
  noExtraContent?: boolean
}[] = [
  { band: 1, ages: '6-8', years: '1-2' },
  { band: 2, ages: '8-10', years: '3-4' },
  { band: 3, ages: '10-12', years: '5-6' },
  { band: 4, ages: '12-14', years: '7-8', noExtraContent: true },
  { band: 5, ages: '14-16', years: '9-10', noExtraContent: true },
]

/**
 * Fallback for responses that carry a language but no `translation` label
 * (next steps, tutor result). All `de`/`uk` content is currently machine-translated.
 */
export function isMachineLang(lang: string): boolean {
  return lang !== 'en'
}

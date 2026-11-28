import { useCallback, useEffect, useMemo, useState } from 'react'
import { isUiLang, type UiLang } from '../lib/i18n'
import { I18nContext, type I18nValue, type TranslateVars } from './context'
import { en, messages, type MessageKey } from './messages'

const STORAGE_KEY = 'edubridge.uiLang'

function initialLang(): UiLang {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (isUiLang(stored)) return stored
  } catch {
    // Storage can be unavailable (private mode); fall through.
  }
  for (const tag of navigator.languages ?? [navigator.language]) {
    const code = tag.slice(0, 2).toLowerCase()
    if (isUiLang(code)) return code
  }
  return 'en'
}

function fill(text: string, vars?: TranslateVars): string {
  if (!vars) return text
  return text.replace(/\{(\w+)\}/g, (match, name: string) =>
    name in vars ? String(vars[name]) : match,
  )
}

/** Holds the site UI language, persisted in localStorage. */
export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [uiLang, setUiLangState] = useState<UiLang>(initialLang)

  const setUiLang = useCallback((lang: UiLang) => {
    setUiLangState(lang)
    try {
      localStorage.setItem(STORAGE_KEY, lang)
    } catch {
      // Not persisted; the choice still applies for this visit.
    }
  }, [])

  useEffect(() => {
    document.documentElement.lang = uiLang
  }, [uiLang])

  const value = useMemo<I18nValue>(() => {
    const table = messages[uiLang]
    return {
      uiLang,
      setUiLang,
      t: (key: MessageKey, vars?: TranslateVars) =>
        fill(table[key] ?? en[key] ?? key, vars),
    }
  }, [uiLang, setUiLang])

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}

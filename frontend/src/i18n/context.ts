import { createContext } from 'react'
import type { UiLang } from '../lib/i18n'
import type { MessageKey } from './messages'

export type TranslateVars = Record<string, string | number>

export type I18nValue = {
  /** Site UI language (header switcher); independent of the diagnosis language. */
  uiLang: UiLang
  setUiLang: (lang: UiLang) => void
  /** Translated UI string with `{name}` placeholders filled from `vars`. */
  t: (key: MessageKey, vars?: TranslateVars) => string
}

export const I18nContext = createContext<I18nValue | null>(null)

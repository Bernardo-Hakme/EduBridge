import { useEffect, useRef, useState } from 'react'
import { useI18n } from '../i18n/useI18n'
import { isMachineLang, UI_LANGUAGES } from '../lib/i18n'
import { MachineTranslationBadge } from './MachineTranslationBadge'

/**
 * Header button that switches the site UI language (persisted). It does not
 * touch the diagnosis language chosen on the test page.
 */
export function LanguageSwitcher() {
  const { uiLang, setUiLang, t } = useI18n()
  const [open, setOpen] = useState(false)
  const root = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const onPointer = (event: PointerEvent) => {
      if (!root.current?.contains(event.target as Node)) setOpen(false)
    }
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  return (
    <div className="relative flex items-center gap-2" ref={root}>
      {isMachineLang(uiLang) && <MachineTranslationBadge compact lang={uiLang} />}
      <button
        aria-expanded={open}
        aria-haspopup="menu"
        aria-label={t('nav.language')}
        className="flex items-center gap-1 rounded-lg border border-slate-300 px-2 py-1.5 text-slate-700 hover:bg-slate-100"
        onClick={() => setOpen((value) => !value)}
        title={t('nav.language')}
        type="button"
      >
        <svg aria-hidden="true" className="h-5 w-5" fill="none" viewBox="0 0 24 24">
          <path
            d="M3 5h10M8 3v2m2.5 0c-.8 4-3.4 7.3-7 9m2.5-6c1 2.3 2.8 4.2 5 5.3"
            stroke="currentColor"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.8}
          />
          <path
            d="M12 21l4.5-10 4.5 10m-7.6-3.5h6.2"
            stroke="currentColor"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.8}
          />
        </svg>
        <span className="text-xs font-bold uppercase">{uiLang}</span>
      </button>
      {open && (
        <ul
          aria-label={t('nav.language')}
          className="absolute right-0 top-full z-50 mt-2 min-w-40 rounded-xl border border-slate-200 bg-white py-1 shadow-lg"
          role="menu"
        >
          {UI_LANGUAGES.map((language) => {
            const checked = language.code === uiLang
            return (
              <li key={language.code} role="none">
                <button
                  aria-checked={checked}
                  className={`flex w-full items-center justify-between gap-3 px-4 py-2 text-left text-sm hover:bg-slate-100 ${
                    checked ? 'font-semibold text-blue-800' : 'text-slate-700'
                  }`}
                  lang={language.code}
                  onClick={() => {
                    setUiLang(language.code)
                    setOpen(false)
                  }}
                  role="menuitemradio"
                  type="button"
                >
                  {language.label}
                  <span aria-hidden="true">{checked ? '✓' : ''}</span>
                </button>
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

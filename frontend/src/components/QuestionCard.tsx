import { useState } from 'react'
import type { AnswerPayload, Question } from '../api/types'
import { useI18n } from '../i18n/useI18n'
import { MachineTranslationBadge } from './MachineTranslationBadge'
import { QuestionVisual } from './QuestionVisual'

/**
 * Presents one client-safe question and forwards the learner's response.
 * Mount with `key={question.item_id}` so the selection resets per question.
 *
 * Never add a countdown or visible clock here: fluency items
 * (`question.fluency`) are untimed by contract (docs/API.md), and response time
 * is only measured silently by the page.
 */
export function QuestionCard({
  question,
  onSubmit,
  disabled = false,
}: {
  /** Prompt payload received from the API; it contains no correct answer. */
  question: Question
  /** Called with the chosen option ID or the typed number. */
  onSubmit: (answer: AnswerPayload) => void
  /** Prevents duplicate submission while the request is in flight. */
  disabled?: boolean
}) {
  const { t } = useI18n()
  const [answer, setAnswer] = useState('')
  const isChoice = question.type === 'multiple_choice' && !!question.options

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!answer.trim() || disabled) return
    onSubmit(
      isChoice ? { chosen_option_id: answer } : { numeric_answer: answer.trim() },
    )
  }

  return (
    <form
      onSubmit={submit}
      className="rounded-2xl border border-slate-200 bg-white p-6"
    >
      <fieldset disabled={disabled}>
        <legend className="mb-2 text-lg font-semibold text-slate-900">
          {question.stem}
        </legend>
        <div className="mb-4 flex flex-wrap gap-2">
          <MachineTranslationBadge
            lang={question.lang}
            translation={question.translation}
          />
          {question.fluency && (
            <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-800">
              {t('question.noTimeLimit')}
            </span>
          )}
        </div>
        <QuestionVisual visual={question.visual} />
        {isChoice ? (
          <div className="grid gap-2 sm:grid-cols-3">
            {question.options!.map((option) => {
              const checked = answer === option.id
              return (
                <label
                  key={option.id}
                  className={`flex cursor-pointer items-center justify-center rounded-xl border-2 px-4 py-4 text-center text-lg font-semibold transition has-[input:focus-visible]:ring-2 has-[input:focus-visible]:ring-blue-500 ${
                    checked
                      ? 'border-blue-700 bg-blue-50 text-blue-900'
                      : 'border-slate-200 hover:border-blue-300'
                  }`}
                >
                  <input
                    checked={checked}
                    className="sr-only"
                    name={`answer-${question.item_id}`}
                    onChange={() => setAnswer(option.id)}
                    type="radio"
                    value={option.id}
                  />
                  {option.text}
                </label>
              )
            })}
          </div>
        ) : (
          <input
            aria-label={t('question.yourAnswer')}
            className="w-full rounded-lg border border-slate-300 p-3 text-lg"
            inputMode="decimal"
            onChange={(event) => setAnswer(event.target.value)}
            placeholder={t('question.typeAnswer')}
            value={answer}
          />
        )}
        <button
          className="mt-5 rounded-lg bg-blue-700 px-6 py-3 font-semibold text-white disabled:opacity-50"
          disabled={disabled || !answer.trim()}
          type="submit"
        >
          {t('question.next')}
        </button>
      </fieldset>
    </form>
  )
}

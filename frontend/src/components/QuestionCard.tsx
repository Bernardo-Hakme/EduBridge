import { useState } from 'react'
import type { Question } from '../api/types'

/** Presents one client-safe prompt and forwards the learner's response. */
export function QuestionCard({
  question,
  onSubmit,
  disabled = false,
}: {
  /** Prompt payload received from the API; it contains no correct answer. */
  question: Question
  /** Called with the text entered or selected by the learner. */
  onSubmit: (answer: string) => void
  /** Prevents duplicate submission while the request is in flight. */
  disabled?: boolean
}) {
  const [answer, setAnswer] = useState('')
  const isChoice = question.type === 'multiple_choice'
  const options = question.options ?? []
  const missingOptions = isChoice && options.length === 0

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (answer.trim()) onSubmit(answer.trim())
  }

  return (
    <form
      onSubmit={submit}
      className="rounded-2xl border border-slate-200 bg-white p-6"
    >
      <p className="mb-5 text-lg font-semibold text-slate-900">
        {question.prompt}
      </p>
      {missingOptions ? (
        <p role="alert" className="rounded-lg bg-red-50 p-3 text-red-800">
          This question has no answer options. Please ask your tutor for help.
        </p>
      ) : isChoice ? (
        <fieldset className="space-y-2">
          <legend className="sr-only">Choose an answer</legend>
          {options.map((option) => (
            <label
              key={option}
              className="flex cursor-pointer items-center gap-3 rounded-lg border border-slate-300 p-3 text-lg has-[:checked]:border-blue-700 has-[:checked]:bg-blue-50"
            >
              <input
                type="radio"
                name={question.id}
                value={option}
                checked={answer === option}
                onChange={() => setAnswer(option)}
                className="h-5 w-5"
              />
              {option}
            </label>
          ))}
        </fieldset>
      ) : (
        <input
          aria-label="Your answer"
          autoComplete="off"
          autoFocus
          className="w-full rounded-lg border border-slate-300 p-3 text-lg"
          inputMode={question.type === 'numeric' ? 'decimal' : undefined}
          value={answer}
          onChange={(event) => setAnswer(event.target.value)}
          placeholder="Type your answer"
          required
        />
      )}
      <button
        className="mt-4 rounded-lg bg-blue-700 px-5 py-3 font-semibold text-white disabled:opacity-50"
        disabled={disabled || missingOptions || !answer.trim()}
        type="submit"
      >
        Submit answer
      </button>
    </form>
  )
}

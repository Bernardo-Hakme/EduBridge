import { useState } from 'react'
import type { AnswerPayload, Question } from '../api/types'

/** Presents one client-safe prompt and forwards the learner's response. */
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
  const [answer, setAnswer] = useState('')

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!answer.trim()) return
    onSubmit(
      question.type === 'multiple_choice'
        ? { chosen_option_id: answer }
        : { numeric_answer: answer.trim() },
    )
  }

  return (
    <form
      onSubmit={submit}
      className="rounded-2xl border border-slate-200 bg-white p-6"
    >
      <p className="mb-5 text-lg font-semibold text-slate-900">
        {question.stem}
      </p>
      {question.translation === 'machine' && (
        <p className="-mt-3 mb-4 text-xs text-slate-500">
          Machine translation, not yet reviewed ({question.lang})
        </p>
      )}
      {question.type === 'multiple_choice' && question.options ? (
        <select
          aria-label="Your answer"
          className="w-full rounded-lg border border-slate-300 p-3"
          value={answer}
          onChange={(event) => setAnswer(event.target.value)}
          required
        >
          <option value="">Choose an answer</option>
          {question.options.map((option) => (
            <option key={option.id} value={option.id}>
              {option.text}
            </option>
          ))}
        </select>
      ) : (
        <input
          aria-label="Your answer"
          className="w-full rounded-lg border border-slate-300 p-3"
          value={answer}
          onChange={(event) => setAnswer(event.target.value)}
          placeholder="Type your answer"
          required
        />
      )}
      <button
        className="mt-4 rounded-lg bg-blue-700 px-5 py-3 font-semibold text-white disabled:opacity-50"
        disabled={disabled || !answer.trim()}
        type="submit"
      >
        Next
      </button>
    </form>
  )
}

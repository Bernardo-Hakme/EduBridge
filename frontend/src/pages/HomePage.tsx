import { SkillGraph } from '../components/SkillGraph'

/** Introduces the product and renders the live skills API graph. */
export function HomePage() {
  return (
    <main className="mx-auto max-w-6xl space-y-8 px-5 py-10">
      <section className="max-w-3xl">
        <p className="font-semibold uppercase tracking-wide text-blue-700">
          hackaTUM 2026 · IMC Trading Charity Challenge
        </p>
        <h1 className="mt-3 text-4xl font-bold tracking-tight text-slate-950">
          Find the missing link in a learner’s math journey.
        </h1>
        <p className="mt-4 text-lg leading-8 text-slate-600">
          EduBridge’s SecondChance diagnostic is designed to help tutors identify
          foundational gaps quickly, so their time can go to the right practice.
          Content is machine-translated and not yet reviewed by teachers.
        </p>
      </section>
      <section>
        <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="text-2xl font-bold">Skill graph (23 MVP skills)</h2>
            <p className="mt-1 text-slate-600">
              Green = mastered · red = gap · purple = blocked · amber = probing · gray = unknown
            </p>
          </div>
        </div>
        <SkillGraph />
      </section>
    </main>
  )
}

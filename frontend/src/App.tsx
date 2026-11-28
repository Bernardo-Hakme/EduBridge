import { Link, Route, Routes } from 'react-router-dom'
import { HomePage } from './pages/HomePage'
import { ResultPage } from './pages/ResultPage'
import { TeacherPage } from './pages/TeacherPage'
import { TestPage } from './pages/TestPage'

/** Provides site navigation and routes for the starter user flows. */
export default function App() {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <nav className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4">
          <Link className="text-xl font-bold text-blue-800" to="/">
            EduBridge
          </Link>
          <div className="flex gap-5 text-sm font-medium text-slate-700">
            <Link to="/test">Try diagnostic</Link>
            <Link to="/teacher">Teacher view</Link>
          </div>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/test" element={<TestPage />} />
        <Route path="/result/:sessionId" element={<ResultPage />} />
        <Route path="/teacher" element={<TeacherPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
      <footer className="mx-auto max-w-6xl px-5 py-8 text-sm text-slate-500">
        Starter template · SecondChance
      </footer>
    </div>
  )
}

/** Fallback for unknown browser routes. */
function NotFoundPage() {
  return (
    <main className="mx-auto max-w-6xl px-5 py-10">
      <h1 className="text-3xl font-bold">Page not found</h1>
      <Link
        className="mt-4 inline-block font-semibold text-blue-700 underline"
        to="/"
      >
        Back to home
      </Link>
    </main>
  )
}

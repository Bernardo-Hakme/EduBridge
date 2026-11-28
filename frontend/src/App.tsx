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
      </Routes>
      <footer className="mx-auto max-w-6xl px-5 py-8 text-sm text-slate-500">
        SecondChance · Demo data is fictional; demo cohort answers are simulated
      </footer>
    </div>
  )
}

import { Link, Route, Routes } from 'react-router-dom'
import { LanguageSwitcher } from './components/LanguageSwitcher'
import { useI18n } from './i18n/useI18n'
import { HomePage } from './pages/HomePage'
import { NextStepsPage } from './pages/NextStepsPage'
import { ResultPage } from './pages/ResultPage'
import { TeacherPage } from './pages/TeacherPage'
import { TestPage } from './pages/TestPage'

/** Provides site navigation, the site language switcher and routes. */
export default function App() {
  const { t } = useI18n()
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <nav className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-4">
          <Link className="text-xl font-bold text-blue-800" to="/">
            EduBridge
          </Link>
          <div className="flex items-center gap-5 text-sm font-medium text-slate-700">
            <Link to="/test">{t('nav.tryDiagnostic')}</Link>
            <Link to="/teacher">{t('nav.teacherView')}</Link>
            <LanguageSwitcher />
          </div>
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/test" element={<TestPage />} />
        <Route path="/next-steps/:sessionId" element={<NextStepsPage />} />
        <Route path="/result/:sessionId" element={<ResultPage />} />
        <Route path="/teacher" element={<TeacherPage />} />
      </Routes>
      <footer className="mx-auto max-w-6xl px-5 py-8 text-sm text-slate-500">
        {t('footer.note')}
      </footer>
    </div>
  )
}

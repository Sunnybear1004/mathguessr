import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Header } from './components/common/Header'
import { MobileNav, Sidebar } from './components/common/Sidebar'
import ConjectureLab from './pages/ConjectureLab'
import Dashboard from './pages/Dashboard'
import MathExplorer from './pages/MathExplorer'
import MyResearch from './pages/MyResearch'
import PatternLab from './pages/PatternLab'
import RegressionLab from './pages/RegressionLab'
import Verification from './pages/Verification'
import { LabProvider } from './state/LabContext'

export default function App() {
  return (
    <LabProvider>
      <BrowserRouter>
        <div className="flex min-h-screen">
          <Sidebar />
          <div className="flex min-w-0 flex-1 flex-col">
            <Header />
            <MobileNav />
            <main className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-8 md:px-8">
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/pattern" element={<PatternLab />} />
                <Route path="/regression" element={<RegressionLab />} />
                <Route path="/conjecture" element={<ConjectureLab />} />
                <Route path="/verify" element={<Verification />} />
                <Route path="/explore" element={<MathExplorer />} />
                <Route path="/research" element={<MyResearch />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </main>
          </div>
        </div>
      </BrowserRouter>
    </LabProvider>
  )
}

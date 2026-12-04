import { lazy, Suspense } from 'react'
import { NavLink, Route, Routes } from 'react-router-dom'
import { Loading } from './components/ui'
import { DEMO, useApi } from './lib/api'
import { useTheme } from './lib/theme'

function DemoBanner() {
  const m = useApi<{ generated_at: string }>('/api/v1/_meta')
  return (
    <span className="badge hypo" title="Frozen copy of real API responses; not updated; simulations and optimisation disabled">
      △ Demo snapshot · static data as of {m.data?.generated_at?.slice(0, 10) ?? '…'}
    </span>
  )
}

const Overview = lazy(() => import('./pages/Overview'))
const MapPage = lazy(() => import('./pages/MapPage'))
const FoodSecurity = lazy(() => import('./pages/FoodSecurity'))
const FamineRisk = lazy(() => import('./pages/FamineRisk'))
const Agriculture = lazy(() => import('./pages/Agriculture'))
const Markets = lazy(() => import('./pages/Markets'))
const Displacement = lazy(() => import('./pages/Displacement'))
const Models = lazy(() => import('./pages/Models'))
const Scenarios = lazy(() => import('./pages/Scenarios'))
const Optimization = lazy(() => import('./pages/Optimization'))
const Observatory = lazy(() => import('./pages/Observatory'))
const Methodology = lazy(() => import('./pages/Methodology'))

const NAV: { group: string; items: [string, string][] }[] = [
  { group: 'Situation', items: [['/', 'Overview'], ['/map', 'Sudan Map'], ['/food-security', 'Food Security'], ['/famine-risk', 'Famine Risk']] },
  { group: 'Drivers', items: [['/agriculture', 'Agricultural Stress'], ['/markets', 'Food Markets'], ['/displacement', 'Displacement']] },
  { group: 'Analysis', items: [['/models', 'Predictive Models'], ['/scenarios', 'Scenario Simulator'], ['/optimization', 'Aid Optimization']] },
  { group: 'Evidence', items: [['/data', 'Data Observatory'], ['/methodology', 'Research & Methodology']] },
]

export default function App() {
  const { theme, toggle } = useTheme()
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <b>THARA</b>
          <small>Sudan food security intelligence &amp; predictive humanitarian modelling</small>
        </div>
        <nav className="nav" aria-label="Main">
          {NAV.map((g) => (
            <div key={g.group}>
              <div className="group">{g.group}</div>
              {g.items.map(([to, label]) => <NavLink key={to} to={to} end={to === '/'}>{label}</NavLink>)}
            </div>
          ))}
        </nav>
        <p className="small muted" style={{ padding: '16px 10px 0' }}>
          Research tool. Model outputs are estimates, never IPC classifications. THARA does not declare famine.
        </p>
      </aside>
      <div className="main">
        <header className="topbar">
          {DEMO && <DemoBanner />}
          <span className="small muted">Data: IPC · FEWS NET · WFP · FAO · IOM DTM · OCHA HDX/HAPI · World Bank</span>
          <span className="spacer" />
          <button onClick={toggle} aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} theme`}>
            {theme === 'light' ? '☾ Dark' : '☀ Light'}
          </button>
        </header>
        <main className="content">
          <Suspense fallback={<Loading what="page" />}>
            <Routes>
              <Route path="/" element={<Overview />} />
              <Route path="/map" element={<MapPage />} />
              <Route path="/food-security" element={<FoodSecurity />} />
              <Route path="/famine-risk" element={<FamineRisk />} />
              <Route path="/agriculture" element={<Agriculture />} />
              <Route path="/markets" element={<Markets />} />
              <Route path="/displacement" element={<Displacement />} />
              <Route path="/models" element={<Models />} />
              <Route path="/scenarios" element={<Scenarios />} />
              <Route path="/optimization" element={<Optimization />} />
              <Route path="/data" element={<Observatory />} />
              <Route path="/methodology" element={<Methodology />} />
              <Route path="*" element={<p>Page not found.</p>} />
            </Routes>
          </Suspense>
        </main>
      </div>
    </div>
  )
}

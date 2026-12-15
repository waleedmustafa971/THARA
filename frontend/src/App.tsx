import { lazy, Suspense, useEffect } from 'react'
import { NavLink, Route, Routes } from 'react-router-dom'
import { MobileNav } from './components/MobileNav'
import type { NavGroup } from './components/MobileNav'
import { Loading } from './components/ui'
import { DEMO, useApi } from './lib/api'
import { useLang } from './lib/i18n'
import { useTheme } from './lib/theme'

function DemoBanner() {
  const m = useApi<{ generated_at: string }>('/api/v1/_meta')
  const { t } = useLang()
  return (
    <span className="badge hypo" title={t('Frozen copy of real API responses; not updated; simulations and optimisation disabled')}>
      △ {t('Demo snapshot · static data as of {date}', { date: m.data?.generated_at?.slice(0, 10) ?? '…' })}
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
const HealthAccess = lazy(() => import('./pages/HealthAccess'))
const Models = lazy(() => import('./pages/Models'))
const Scenarios = lazy(() => import('./pages/Scenarios'))
const Optimization = lazy(() => import('./pages/Optimization'))
const Observatory = lazy(() => import('./pages/Observatory'))
const Methodology = lazy(() => import('./pages/Methodology'))
const Report = lazy(() => import('./pages/Report'))
const Glossary = lazy(() => import('./pages/Glossary'))

const NAV: NavGroup[] = [
  { group: 'Situation', items: [['/', 'Overview'], ['/map', 'Sudan Map'], ['/food-security', 'Food Security'], ['/famine-risk', 'Famine Risk']] },
  { group: 'Plain language', items: [['/report', 'Situation Report'], ['/glossary', 'Terminology']] },
  { group: 'Drivers', items: [['/agriculture', 'Agricultural Stress'], ['/markets', 'Food Markets'], ['/displacement', 'Displacement'], ['/health-access', 'Health & Access']] },
  { group: 'Analysis', items: [['/models', 'Predictive Models'], ['/scenarios', 'Scenario Simulator'], ['/optimization', 'Aid Optimization']] },
  { group: 'Evidence', items: [['/data', 'Data Observatory'], ['/methodology', 'Research & Methodology']] },
]

export default function App() {
  const { theme, toggle } = useTheme()
  const { t, lang, setLang } = useLang()
  useEffect(() => { document.title = t('THARA — Sudan food security intelligence') }, [t])
  return (
    <div className="shell">
      <MobileNav nav={NAV} />
      <aside className="sidebar">
        <div className="brand">
          <b>THARA</b>
          <small>{t('Sudan food security intelligence & predictive humanitarian modelling')}</small>
        </div>
        <nav className="nav" aria-label={t('Main')}>
          {NAV.map((g) => (
            <div key={g.group}>
              <div className="group">{t(g.group)}</div>
              {g.items.map(([to, label]) => <NavLink key={to} to={to} end={to === '/'}>{t(label)}</NavLink>)}
            </div>
          ))}
        </nav>
        <p className="small muted" style={{ padding: '16px 10px 0' }}>
          {t('Research tool. Model outputs are estimates, never IPC classifications. THARA does not declare famine.')}
        </p>
      </aside>
      <div className="main">
        <header className="topbar">
          {DEMO && <DemoBanner />}
          <span className="small muted">{t('Data: IPC · FEWS NET · WFP · FAO · IOM DTM · OCHA HDX/HAPI · World Bank')}</span>
          <span className="spacer" />
          {/* each option is labelled in its own language so it can be found without reading the other */}
          <button onClick={() => setLang(lang === 'ar' ? 'en' : 'ar')} lang={lang === 'ar' ? 'en' : 'ar'}
            aria-label={lang === 'ar' ? 'Switch to English' : 'التبديل إلى العربية'}>
            {lang === 'ar' ? 'English' : 'العربية'}
          </button>
          <button onClick={toggle} aria-label={t(theme === 'light' ? 'Switch to dark theme' : 'Switch to light theme')}>
            {theme === 'light' ? `☾ ${t('Dark')}` : `☀ ${t('Light')}`}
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
              <Route path="/health-access" element={<HealthAccess />} />
              <Route path="/models" element={<Models />} />
              <Route path="/scenarios" element={<Scenarios />} />
              <Route path="/optimization" element={<Optimization />} />
              <Route path="/data" element={<Observatory />} />
              <Route path="/methodology" element={<Methodology />} />
              <Route path="/report" element={<Report />} />
              <Route path="/glossary" element={<Glossary />} />
              <Route path="*" element={<p>{t('Page not found.')}</p>} />
            </Routes>
          </Suspense>
        </main>
      </div>
    </div>
  )
}

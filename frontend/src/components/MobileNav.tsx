import { useEffect, useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { useLang } from '../lib/i18n'
import { useTheme } from '../lib/theme'

export type NavGroup = { group: string; items: [string, string][] }

const ICONS: Record<string, string> = {
  home: 'M3 11.5 12 4l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z',
  map: 'M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zm0 0v14m6-12v14',
  report: 'M7 3h7l5 5v12a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zm7 0v5h5M9 13h6M9 17h6',
  risk: 'M12 3 2 20h20L12 3zm0 6v5m0 3v.5',
  more: 'M4 6h16M4 12h16M4 18h16',
}

function Icon({ name }: { name: string }) {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round"><path d={ICONS[name]} /></svg>
  )
}

const TABS: [string, string, string][] = [
  ['/', 'Home', 'home'], ['/map', 'Map', 'map'], ['/report', 'Report', 'report'], ['/famine-risk', 'Risk', 'risk'],
]

/** Phone layout: a top app bar, a bottom tab bar and a full-screen menu with every page and the settings. */
export function MobileNav({ nav }: { nav: NavGroup[] }) {
  const { t, lang, setLang } = useLang()
  const { theme, toggle } = useTheme()
  const [open, setOpen] = useState(false)
  const loc = useLocation()
  useEffect(() => { setOpen(false) }, [loc.pathname])
  useEffect(() => {
    document.body.classList.toggle('menu-open', open)
    if (!open) return
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open])
  const title = nav.flatMap((g) => g.items).find(([to]) => to === loc.pathname)?.[1]
  return (
    <>
      <header className="appbar">
        <b className="appbar-brand">THARA</b>
        <span className="appbar-title">{title ? t(title) : ''}</span>
        <button className="icon-btn" onClick={() => setLang(lang === 'ar' ? 'en' : 'ar')} lang={lang === 'ar' ? 'en' : 'ar'}
          aria-label={lang === 'ar' ? 'Switch to English' : 'التبديل إلى العربية'}>{lang === 'ar' ? 'EN' : 'ع'}</button>
      </header>

      <nav className="tabbar" aria-label={t('Main')}>
        {TABS.map(([to, label, icon]) => (
          <NavLink key={to} to={to} end={to === '/'} className="tab"><Icon name={icon} /><span>{t(label)}</span></NavLink>
        ))}
        <button className={`tab ${open ? 'active' : ''}`} onClick={() => setOpen((o) => !o)} aria-expanded={open}
          aria-controls="mobile-menu"><Icon name="more" /><span>{t('More')}</span></button>
      </nav>

      {open && (
        <div id="mobile-menu" className="sheet-menu" role="dialog" aria-modal="true" aria-label={t('All pages')}>
          <div className="sheet-head">
            <b>{t('All pages')}</b>
            <button className="icon-btn" onClick={() => setOpen(false)} aria-label={t('Close menu')}>✕</button>
          </div>
          {nav.map((g) => (
            <div key={g.group} className="sheet-group">
              <div className="group">{t(g.group)}</div>
              {g.items.map(([to, label]) => <NavLink key={to} to={to} end={to === '/'}>{t(label)}</NavLink>)}
            </div>
          ))}
          <div className="sheet-group">
            <div className="group">{t('Settings')}</div>
            <div className="sheet-settings">
              <button onClick={() => setLang(lang === 'ar' ? 'en' : 'ar')} lang={lang === 'ar' ? 'en' : 'ar'}>{lang === 'ar' ? 'English' : 'العربية'}</button>
              <button onClick={toggle}>{theme === 'light' ? `☾ ${t('Dark')}` : `☀ ${t('Light')}`}</button>
            </div>
          </div>
          <p className="small muted" style={{ padding: '12px 4px' }}>
            {t('Research tool. Model outputs are estimates, never IPC classifications. THARA does not declare famine.')}
          </p>
        </div>
      )}
    </>
  )
}

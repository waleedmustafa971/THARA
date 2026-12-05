import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { CATEGORIES, GLOSSARY } from '../lib/glossary'
import type { GlossaryCat } from '../lib/glossary'
import { L, useLang } from '../lib/i18n'

/** Plain-language terminology table, English and Arabic. */
export default function Glossary() {
  const { t, lang } = useLang()
  const [q, setQ] = useState('')
  const [cat, setCat] = useState<GlossaryCat | 'all'>('all')
  const rows = useMemo(() => {
    const s = q.trim().toLowerCase()
    return GLOSSARY.filter((g) => (cat === 'all' || g.cat === cat) &&
      (!s || [g.en, g.ar, g.def_en, g.def_ar].some((x) => x.toLowerCase().includes(s))))
  }, [q, cat])
  const catName = (id: GlossaryCat) => { const c = CATEGORIES.find((x) => x.id === id)!; return lang === 'ar' ? c.ar : c.en }
  return (
    <div>
      <div className="page-head">
        <h1>{t('Terminology')}</h1>
        <p><L en={<>The words used on this site, explained in everyday language. Each term is given in English and Arabic.
          The <Link to="/report">situation report</Link> uses these terms.</>}
          ar={<>المصطلحات المستخدمة في هذا الموقع، مشروحة بلغة بسيطة. يُذكر كل مصطلح بالعربية والإنجليزية. ويستخدم
          <Link to="/report"> تقرير الوضع</Link> هذه المصطلحات.</>} /></p>
      </div>
      <div className="controls">
        <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('Search terms…')}
          aria-label={t('Search terms')} className="grow" />
        <div className="chips" role="radiogroup" aria-label={t('Topic')}>
          <button role="radio" aria-checked={cat === 'all'} className={`chip ${cat === 'all' ? 'on' : ''}`} onClick={() => setCat('all')}>{t('All topics')}</button>
          {CATEGORIES.map((c) => (
            <button key={c.id} role="radio" aria-checked={cat === c.id} className={`chip ${cat === c.id ? 'on' : ''}`}
              onClick={() => setCat(c.id)}>{lang === 'ar' ? c.ar : c.en}</button>
          ))}
        </div>
      </div>
      <div className="card">
        <table className="data glossary">
          <thead><tr><th>{t('Term')}</th><th>{t('What it means')}</th><th>{lang === 'ar' ? 'English' : 'العربية'}</th><th>{t('Topic')}</th></tr></thead>
          <tbody>
            {rows.map((g) => (
              <tr key={g.id} id={g.id}>
                <td className="term"><b>{lang === 'ar' ? g.ar : g.en}</b></td>
                <td className="def">{lang === 'ar' ? g.def_ar : g.def_en}</td>
                <td className="other" lang={lang === 'ar' ? 'en' : 'ar'} dir={lang === 'ar' ? 'ltr' : 'rtl'}>{lang === 'ar' ? g.en : g.ar}</td>
                <td className="cat small muted">{catName(g.cat)}</td>
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan={4} className="muted">{t('No matching terms.')}</td></tr>}
          </tbody>
        </table>
      </div>
      <p className="small muted" style={{ marginTop: 10 }}>{t('{n} of {total} terms', { n: rows.length, total: GLOSSARY.length })}</p>
    </div>
  )
}

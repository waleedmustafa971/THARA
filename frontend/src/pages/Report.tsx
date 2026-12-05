import { Link } from 'react-router-dom'
import { Card, ErrorBox, Loading, NatureBadge, Notice } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtInt, fmtMonth, fmtNum, fmtPct, fmtPeople, isNum } from '../lib/format'
import { analysisLabel, L, ltr, useLang } from '../lib/i18n'

/** Bar for a 0–1 share, labelled with its percentage. */
function ShareBar({ v }: { v: number }) {
  return (
    <span className="sharebar" aria-hidden="true">
      <span style={{ width: `${Math.max(0, Math.min(1, v)) * 100}%` }} />
    </span>
  )
}

/** Plain-language situation report for decision makers and the public, written from the latest data. */
export default function Report() {
  const r = useApi<J>('/api/v1/report')
  const { t, lang } = useLang()
  if (r.error) return <ErrorBox error={r.error} />
  if (!r.data) return <Loading what="report" />
  const d = r.data
  const ipc = d.ipc
  const nm = (x: J, k = 'name') => (lang === 'ar' ? x[`${k}_ar`] : x[`${k}_en`]) ?? x[`${k}_en`]
  const states: J[] = d.states ?? []
  const worst = states.slice(0, 3)
  const over50 = states.filter((s) => s.share >= 0.5).length
  const m = d.model
  const pr = d.prices
  const dp = d.displacement
  const hv = d.harvest
  const nu = d.nutrition
  const proj: J[] = ipc.projections ?? []
  const [p1, p2] = proj
  const ps = String(ipc.period ?? '').split(' – ')
  const period = ps.length === 2 ? `${fmtMonth(ps[0])} – ${fmtMonth(ps[1])}` : ltr(ipc.period ?? '')
  const list = (xs: J[]) => {
    const names = xs.map((s) => `${nm(s)} (${fmtPct(s.share, 0)})`)
    if (names.length < 2) return names.join('')
    return lang === 'ar' ? `${names.slice(0, -1).join('، ')} و${names[names.length - 1]}` : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`
  }

  return (
    <div className="report">
      <div className="page-head">
        <h1>{t('Situation report')}</h1>
        <p><L en={<>A plain-language summary of food insecurity in Sudan for decision makers and the public, written from the
          latest data in THARA (IPC analysis of {analysisLabel(ipc.analysis)}). Unfamiliar words are explained in
          the <Link to="/glossary">terminology</Link> table.</>}
          ar={<>ملخص بلغة بسيطة لانعدام الأمن الغذائي في السودان، موجَّه لصنّاع القرار وعامة الناس، ومكتوب من أحدث البيانات في
          THARA (تحليل التصنيف المرحلي لشهر {analysisLabel(ipc.analysis)}). تجد شرح المصطلحات غير المألوفة في
          <Link to="/glossary"> جدول المصطلحات</Link>.</>} /></p>
        <div className="controls no-print" style={{ marginTop: 8 }}>
          <button className="primary" onClick={() => window.print()}>{t('Print or save as PDF')}</button>
          <Link to="/glossary">{t('Terminology →')}</Link>
        </div>
      </div>

      <Notice kind="crit"><L
        en={<><b>Official figures and estimates are kept apart.</b> Numbers marked “official” come from the IPC, the body that
          classifies hunger. Numbers marked “model estimate” are THARA’s own calculations: they can be wrong and are not IPC
          classifications. THARA does not declare famine.</>}
        ar={<><b>الأرقام الرسمية والتقديرات منفصلة دائمًا.</b> الأرقام الموسومة «رسمي» مصدرها التصنيف المرحلي المتكامل، الجهة التي
          تصنّف الجوع. أما الأرقام الموسومة «تقدير نموذج» فهي حسابات THARA الخاصة: قد تكون خاطئة وليست تصنيفات رسمية. لا يعلن
          THARA المجاعة.</>} /></Notice>

      <Card title={t('Key messages')} className="key-messages">
        <ol>
          <li><L en={<><b>{fmtPeople(ipc.phase3plus_population)} people</b>, {fmtPct(ipc.phase3plus_share, 0)} of the
            {' '}{fmtPeople(ipc.population_analyzed)} analysed, face Crisis-level hunger or worse (IPC Phase 3+) in {period}.</>}
            ar={<><b>{fmtPeople(ipc.phase3plus_population)} شخص</b>، أي {fmtPct(ipc.phase3plus_share, 0)} من
              {' '}{fmtPeople(ipc.population_analyzed)} شملهم التحليل، يواجهون جوعًا بمستوى الأزمة أو أسوأ (المرحلة 3 فأعلى)
              {' '}خلال الفترة {period}.</>} /> <NatureBadge nature="official_assessment" /></li>
          <li><L en={<><b>{fmtPeople(ipc.phase4_population)}</b> are in Emergency (Phase 4) and <b>{fmtInt(ipc.phase5_population)}</b> in
            Catastrophe (Phase 5), the most severe level for households.</>}
            ar={<><b>{fmtPeople(ipc.phase4_population)}</b> في مرحلة الطوارئ (المرحلة 4)، و<b>{fmtInt(ipc.phase5_population)}</b> في
              مرحلة الكارثة (المرحلة 5)، وهي أشد مستوى للأسر.</>} /></li>
          {worst.length > 0 && <li><L en={<>Hunger is most severe in <b>{list(worst)}</b>. In {over50} of {states.length} states, at
            least half of the people analysed are in Phase 3+.</>}
            ar={<>الجوع أشد ما يكون في <b>{list(worst)}</b>. وفي {over50} من أصل {states.length} ولاية، نصف من شملهم التحليل
              على الأقل في المرحلة 3 فأعلى.</>} /></li>}
          {m && <li><L en={<>THARA’s model expects at least 1 in 5 people to be in Phase 3+ in <b>{m.n_high} of {m.n} localities</b> from
            {' '}{fmtMonth(m.target_period_start)} (probability above 0.8).</>}
            ar={<>يتوقع نموذج THARA أن يكون شخص واحد على الأقل من كل خمسة في المرحلة 3 فأعلى في <b>{m.n_high} من أصل {m.n} محلية</b>
              {' '}اعتبارًا من {fmtMonth(m.target_period_start)} (باحتمال يزيد على 0.8).</>} /> <NatureBadge nature="model_estimate" /></li>}
          {pr && isNum(pr.yoy_inflation) && <li><L en={<>Sorghum, the main staple food, cost <b>{pr.yoy_inflation >= 0 ? '+' : ''}{fmtPct(pr.yoy_inflation, 0)}</b> more
            in {fmtMonth(pr.month)} than a year earlier (median of {fmtInt(pr.n_markets)} markets).</>}
            ar={<>بلغ سعر الذرة الرفيعة، الغذاء الأساسي، في {fmtMonth(pr.month)} <b>{pr.yoy_inflation >= 0 ? '+' : ''}{fmtPct(pr.yoy_inflation, 0)}</b> مقارنةً
              بالعام السابق (وسيط {fmtInt(pr.n_markets)} سوقًا).</>} /></li>}
          {dp && <li><L en={<><b>{fmtPeople(dp.idps)} people</b> were displaced by conflict inside Sudan at the end of {fmtMonth(dp.observation_date)}.</>}
            ar={<><b>{fmtPeople(dp.idps)} شخص</b> نازحون داخل السودان بسبب النزاع حتى نهاية {fmtMonth(dp.observation_date)}.</>} /></li>}
          {hv && <li><L en={<>The {hv.ag_year} harvest of sorghum and millet was below the previous five-year average in <b>{hv.n_states > 0 ? `${hv.n_below} of ${hv.n_states}` : '—'} states</b>
            {' '}(typical change {fmtPct(hv.median_change, 0)}).</>}
            ar={<>جاء حصاد الذرة الرفيعة والدخن لموسم {hv.ag_year} أقل من متوسط السنوات الخمس السابقة في <b>{hv.n_below} من أصل {hv.n_states} ولاية</b>
              {' '}(التغير المعتاد {fmtPct(hv.median_change, 0)}).</>} /></li>}
        </ol>
      </Card>

      <div className="grid g2 report-grid">
        <Card title={t('1 · How many people are going hungry?')} right={<NatureBadge nature="official_assessment" />}>
          <div className="big-numbers">
            <div><span>{fmtPeople(ipc.phase3plus_population)}</span><small>{t('Phase 3+ (Crisis or worse)')}</small></div>
            <div><span>{fmtPeople(ipc.phase4_population)}</span><small>{t('Phase 4 (Emergency)')}</small></div>
            <div><span>{fmtInt(ipc.phase5_population)}</span><small>{t('Phase 5 (Catastrophe)')}</small></div>
          </div>
          <L en={<p>That is roughly <b>{Math.round((ipc.phase3plus_share ?? 0) * 10)} in every 10 people</b> analysed. These people
            cannot meet their basic food needs without selling essential assets or going without.</p>}
            ar={<p>أي نحو <b>{Math.round((ipc.phase3plus_share ?? 0) * 10)} من كل 10 أشخاص</b> شملهم التحليل. لا يستطيع هؤلاء تلبية
              احتياجاتهم الغذائية الأساسية إلا ببيع أصول أساسية أو بالاستغناء عن الطعام.</p>} />
          {ipc.previous && <p className="small muted"><L
            en={<>The previous analysis ({analysisLabel(ipc.previous.analysis)}) counted {fmtPeople(ipc.previous.value)} people in Phase 3+.
              Each analysis covers a different season and set of areas, so the difference is not a precise trend.</>}
            ar={<>أحصى التحليل السابق ({analysisLabel(ipc.previous.analysis)}) {fmtPeople(ipc.previous.value)} شخص في المرحلة 3 فأعلى.
              يغطي كل تحليل موسمًا مختلفًا ومجموعة مختلفة من المناطق، لذلك لا يمثّل الفرق اتجاهًا دقيقًا.</>} /></p>}
          <p className="small"><a href={ipc.source_url} target="_blank" rel="noreferrer">{t('Source: IPC via HDX')}</a></p>
        </Card>

        <Card title={t('2 · Where is it worst?')} sub={t('States by share of people in Phase 3+')} right={<NatureBadge nature="official_assessment" />}>
          <table className="data">
            <thead><tr><th>{t('State')}</th><th className="num">{t('People in Phase 3+')}</th><th>{t('Share')}</th></tr></thead>
            <tbody>
              {states.slice(0, 8).map((s) => (
                <tr key={s.geo_id}><td>{nm(s)}</td><td className="num">{fmtPeople(s.phase3plus_population)}</td>
                  <td><span className="share-cell"><ShareBar v={s.share} /><span className="num">{fmtPct(s.share, 0)}</span></span></td></tr>
              ))}
            </tbody>
          </table>
          <p className="small muted" style={{ marginTop: 8 }}>{t('Top 8 of {n} states. Shares are of the population the IPC analysed in each state.', { n: states.length })}</p>
        </Card>

        <Card title={t('3 · What is expected in the coming months?')}>
          {(p1 || p2) && <>
            <h3>{t('Official IPC projections')} <NatureBadge nature="official_projection" /></h3>
            <ul>
              {[p1, p2].filter(Boolean).map((p: J) => {
                const pp = String(p.period).split(' – ')
                return <li key={p.name}><L en={<>{fmtMonth(pp[0])} – {fmtMonth(pp[1])}: <b>{fmtPct(p.ipc_phase3plus_share, 0)}</b> of the
                  {' '}{fmtPeople(p.ipc_population_analyzed)} people in projected areas expected in Phase 3+.</>}
                  ar={<>{fmtMonth(pp[0])} – {fmtMonth(pp[1])}: يُتوقع أن يكون <b>{fmtPct(p.ipc_phase3plus_share, 0)}</b> من
                    {' '}{fmtPeople(p.ipc_population_analyzed)} شخص في المناطق المشمولة بالإسقاط في المرحلة 3 فأعلى.</>} /></li>
              })}
            </ul>
            <p className="small muted">{t('IPC projected only part of the country, so these shares are not comparable to the national figure.')}</p>
          </>}
          {m && <>
            <h3 style={{ marginTop: 12 }}>{t('THARA early warning')} <NatureBadge nature="model_estimate" /></h3>
            <L en={<p>For the period starting {fmtMonth(m.target_period_start)}, the model rates <b>{m.n_high} of {m.n}</b> localities as very
              likely (above 0.8) to have at least 20% of people in Phase 3+. Highest estimated shares:</p>}
              ar={<p>للفترة التي تبدأ في {fmtMonth(m.target_period_start)}، يقدّر النموذج أن <b>{m.n_high} من أصل {m.n}</b> محلية مرجَّح جدًا
                (باحتمال يزيد على 0.8) أن يكون 20% على الأقل من سكانها في المرحلة 3 فأعلى. أعلى النسب المقدَّرة:</p>} />
            <table className="data">
              <thead><tr><th>{t('Locality')}</th><th>{t('State')}</th><th className="num">{t('Estimate')}</th><th className="num">{t('Likely range')}</th></tr></thead>
              <tbody>{(m.top ?? []).map((x: J) => (
                <tr key={x.geo_id}><td>{nm(x)}</td><td>{nm(x, 'state')}</td><td className="num">{fmtPct(x.point, 0)}</td>
                  <td className="num">{fmtPct(x.lower, 0)}–{fmtPct(x.upper, 0)}</td></tr>))}</tbody>
            </table>
            <p className="small muted" style={{ marginTop: 6 }}>{t('Model estimates are not IPC classifications. Ranges are 90% intervals. See Famine Risk for all localities.')}</p>
          </>}
        </Card>

        <Card title={t('4 · What is driving it?')}>
          <ul className="drivers">
            <li><b>{t('Conflict and displacement.')}</b>{' '}{dp ? <L
              en={<>{fmtPeople(dp.idps)} people are displaced inside Sudan. Fighting cuts off farms, markets and aid, and displaced
                families usually lose their food stocks and income.</>}
              ar={<>{fmtPeople(dp.idps)} شخص نازحون داخل السودان. يقطع القتال الطريق إلى المزارع والأسواق والمساعدات، وتفقد الأسر
                النازحة عادةً مخزونها الغذائي ودخلها.</>} /> : '—'}</li>
            <li><b>{t('Food prices.')}</b>{' '}{pr && isNum(pr.yoy_inflation) ? <L
              en={<>Sorghum prices rose {fmtPct(pr.yoy_inflation, 0)} in a year. When prices rise faster than incomes, families buy less
                food. Markets in the worst-hit areas often stop reporting, so true prices there may be higher.</>}
              ar={<>ارتفعت أسعار الذرة الرفيعة {fmtPct(pr.yoy_inflation, 0)} خلال عام. حين ترتفع الأسعار أسرع من الدخل تشتري الأسر غذاءً
                أقل. وكثيرًا ما تتوقف الأسواق في أشد المناطق تضررًا عن الإبلاغ، فقد تكون الأسعار الفعلية فيها أعلى.</>} /> : '—'}</li>
            <li><b>{t('Harvests.')}</b>{' '}{hv ? <L
              en={<>In {hv.n_below} of {hv.n_states} states the {hv.ag_year} sorghum and millet harvest was below the previous five years
                (typical change {fmtPct(hv.median_change, 0)}). A poor harvest means less food in local markets and lower farm income.</>}
              ar={<>في {hv.n_below} من أصل {hv.n_states} ولاية، جاء حصاد الذرة الرفيعة والدخن لموسم {hv.ag_year} أقل من السنوات الخمس
                السابقة (التغير المعتاد {fmtPct(hv.median_change, 0)}). يعني ضعف الحصاد غذاءً أقل في الأسواق المحلية ودخلًا أقل للمزارعين.</>} /> : '—'}</li>
            <li><b>{t('Rain and vegetation.')}</b>{' '}<L
              en={<>Satellite data on rain and crop greenness are tracked on the <Link to="/agriculture">Agricultural Stress</Link> page.
                In 2021–2026 they explain much less of the change in hunger than conflict does.</>}
              ar={<>تُتابَع بيانات الأقمار الصناعية عن الأمطار وخضرة المحاصيل في صفحة <Link to="/agriculture">الإجهاد الزراعي</Link>.
                وفي الفترة 2021–2026 تفسّر هذه البيانات قدرًا أقل بكثير من تغيّر الجوع مقارنةً بالنزاع.</>} /></li>
          </ul>
        </Card>

        <Card title={t('5 · Children’s nutrition and health')}>
          {nu ? <>
            <L en={<p>The last large nutrition survey (S3M II, <b>{nu.s3m_year}</b>, before the war) found <b>{fmtNum(nu.wasting_pct, 1)}%</b> of
              children under five wasted (too thin) and <b>{fmtNum(nu.stunting_pct, 1)}%</b> stunted (too short for their age).</p>}
              ar={<p>وجد آخر مسح تغذوي واسع (S3M II، عام <b>{nu.s3m_year}</b>، قبل الحرب) أن <b>{fmtNum(nu.wasting_pct, 1)}%</b> من
                الأطفال دون الخامسة مصابون بالهزال (نحافة شديدة) و<b>{fmtNum(nu.stunting_pct, 1)}%</b> مصابون بالتقزّم (قِصَر بالنسبة للعمر).</p>} />
            <L en={<p>For {nu.caseload_year}, the Nutrition Cluster plans to treat about <b>{fmtPeople(nu.gam_caseload)}</b> children for acute
              malnutrition, including <b>{fmtPeople(nu.sam_caseload)}</b> with the severe, life-threatening form. These are planning
              estimates, not survey results.</p>}
              ar={<p>يخطط قطاع التغذية لعام {nu.caseload_year} لعلاج نحو <b>{fmtPeople(nu.gam_caseload)}</b> طفل من سوء التغذية الحاد،
                منهم <b>{fmtPeople(nu.sam_caseload)}</b> مصابون بالشكل الوخيم المهدِّد للحياة. هذه تقديرات تخطيطية لا نتائج مسوح.</p>} />
          </> : <p className="muted">{t('No nutrition data available.')}</p>}
          {d.under5_mortality && <p className="small muted"><L
            en={<>Nationally, about {fmtNum(d.under5_mortality.value, 0)} of every 1,000 children died before age five in {d.under5_mortality.yr}
              (modelled estimate). No local death rates are openly available.</>}
            ar={<>على المستوى الوطني، توفي نحو {fmtNum(d.under5_mortality.value, 0)} من كل 1000 طفل قبل بلوغ الخامسة في عام {d.under5_mortality.yr}
              (تقدير بالنماذج). ولا تتوفر بيانات مفتوحة عن معدلات الوفيات على المستوى المحلي.</>} /></p>}
        </Card>

        <Card title={t('6 · How confident can we be?')}>
          <L en={<p>Recent data exist for <b>{d.coverage?.well_observed ?? 0} of 189 localities</b> in all six areas THARA tracks; the rest
            have gaps. Where data are missing, THARA shows “no data”, never zero.</p>}
            ar={<p>تتوفر بيانات حديثة في المجالات الستة التي يتابعها THARA لـ<b>{d.coverage?.well_observed ?? 0} من أصل 189 محلية</b>،
              وفي البقية فجوات. وحيث تغيب البيانات يعرض THARA «لا توجد بيانات»، ولا يعرض صفرًا أبدًا.</p>} />
          <ul className="small">
            <L en={<>
              <li>The newest nutrition survey is from 2018, before the war.</li>
              <li>Population figures predate the mass displacement since 2023, so local shares can be distorted.</li>
              <li>Markets in conflict areas often stop reporting exactly when conditions are worst.</li>
              <li>The model learns from only six IPC rounds; treat its estimates as a prompt for attention, not a verdict.</li>
            </>} ar={<>
              <li>أحدث مسح تغذوي يعود إلى عام 2018، قبل الحرب.</li>
              <li>أرقام السكان سابقة للنزوح الواسع منذ 2023، لذا قد تكون النسب المحلية مشوَّهة.</li>
              <li>كثيرًا ما تتوقف الأسواق في مناطق النزاع عن الإبلاغ تحديدًا حين تكون الأوضاع في أسوأ حالاتها.</li>
              <li>يتعلم النموذج من ست جولات فقط للتصنيف المرحلي؛ فاعتبر تقديراته منبّهًا للانتباه لا حكمًا نهائيًا.</li>
            </>} />
          </ul>
        </Card>
      </div>

      <Card title={t('7 · How to use this report')} className="use-report">
        <div className="grid g2">
          <div>
            <h3>{t('Use it to')}</h3>
            <ul><L en={<>
              <li>See the scale of hunger and where it is most severe.</li>
              <li>Decide which areas need closer attention and up-to-date assessments.</li>
              <li>Ask what is missing: grey areas on the map are places where nobody has recent information.</li>
            </>} ar={<>
              <li>معرفة حجم الجوع وأين يكون أشد.</li>
              <li>تحديد المناطق التي تحتاج إلى متابعة أدق وتقييمات حديثة.</li>
              <li>السؤال عمّا ينقص: المناطق الرمادية على الخريطة أماكن لا تتوفر عنها معلومات حديثة.</li>
            </>} /></ul>
          </div>
          <div>
            <h3>{t('Do not use it to')}</h3>
            <ul><L en={<>
              <li>Declare famine or replace an IPC analysis: only the IPC and its Famine Review Committee can do that.</li>
              <li>Treat model estimates or scenarios as facts.</li>
              <li>Assume an area is safe because it shows no data.</li>
            </>} ar={<>
              <li>إعلان المجاعة أو الاستعاضة عن تحليل التصنيف المرحلي: لا يملك ذلك إلا التصنيف المرحلي ولجنة مراجعة المجاعة التابعة له.</li>
              <li>اعتبار تقديرات النموذج أو السيناريوهات حقائق.</li>
              <li>افتراض أن منطقة ما آمنة لأنها لا تُظهر بيانات.</li>
            </>} /></ul>
          </div>
        </div>
        <p className="small muted" style={{ marginTop: 8 }}>{t('Sources: IPC, IOM DTM, WFP, FEWS NET, JRC ASAP, UNICEF/Nutrition Cluster, Federal Ministry of Health (S3M II), World Bank. Full details on the Data Observatory page.')}</p>
      </Card>
    </div>
  )
}

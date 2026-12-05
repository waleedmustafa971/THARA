import { Card, Notice } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtNum } from '../lib/format'
import { useLang } from '../lib/i18n'

function Live({ model, metric, split = 'rolling_origin', d = 3 }: { model: string; metric: string; split?: string; d?: number }) {
  const e = useApi<J>(`/api/v1/models/${model}/evaluation`)
  const m = (e.data?.metrics ?? []).find((x: J) => x.metric === metric && x.split_strategy === split && x.segment === 'all')
  return <b>{m ? fmtNum(m.value, d) : '…'}</b>
}

export default function Methodology() {
  const { lang } = useLang()
  const cmp = useApi<J[]>('/api/v1/models/comparison/food-security')
  const ro = (cmp.data ?? []).filter((r: J) => r.split_strategy === 'rolling_origin')
  const mae = (m: string) => fmtNum(ro.find((r: J) => r.model === m)?.mae, 3)
  const bench = (cmp.data ?? []).find((r: J) => r.model === 'benchmark_ipc_projection')
  const en = (
    <div className="prose">
      <div className="page-head">
        <h1>Research &amp; methodology</h1>
        <p>How THARA collects, processes and models data, what its models can and cannot do, and the ethical rules it follows.
          Numbers on this page are read live from the model registry.</p>
      </div>
      <Notice kind="crit">THARA is a research and decision-support tool. It never presents model output as an official IPC
        classification and never declares famine. Official classifications come only from the IPC and its Famine Review Committee.</Notice>

      <Card title="1 · Data principles">
        <ul>
          <li><b>Real data, full provenance.</b> Every observation records its source, original URL, retrieval time, publication date,
            snapshot, processing version and a <i>data nature</i> label: observed, official assessment/projection, IPC-compatible
            (FEWS NET), satellite estimate, planning figure, derived, model estimate or hypothetical scenario.</li>
          <li><b>Three layers.</b> Raw (immutable, checksummed snapshots with manifests) → processed (unified observation schema,
            harmonised geography) → analytical (feature tables, model outputs).</li>
          <li><b>Missing is never zero.</b> Missing values keep a missingness status (<code>missing_in_source</code>,
            <code> not_analysed</code>, <code>partial_period</code>). For example, IPC projections that classified only part of the
            population publish zeros for unprojected areas; THARA stores these as <i>not analysed</i> and recomputes shares over the
            classified population.</li>
          <li><b>No silent imputation.</b> Models use explicit missingness indicators per domain; each estimate reports which input
            domains were available and an observation status.</li>
          <li><b>Credentials and restrictions respected.</b> Sources that need registration (IPC API, ACLED, NASA Earthdata) have optional
            connectors driven by environment variables; they never run without credentials and restrictions are never bypassed.</li>
        </ul>
      </Card>

      <Card title="2 · Geography">
        <p>OCHA COD-AB boundaries (country, 18 states plus Abyei PCA, 189 localities) with COD-PS 2025 population. Source place names are
          matched by p-code, then exact normalised alias within state, then fuzzy match within state, then curated aliases, then the
          HDX HAPI crosswalk; IPC areas that are not a single locality (IDP/refugee groups, urban sub-areas, multi-locality groups) are
          kept as their own units with a component crosswalk. WFP markets are placed by point-in-polygon. Every match records its method.</p>
      </Card>

      <Card title="3 · Models">
        <h3>A · IPC outcome forecasting (3-month lead)</h3>
        <p>Targets are official IPC current-analysis shares per locality. Features are lagged so that only information available at
          the issue month is used, with publication lags applied identically in training and forecasting. Candidates: persistence,
          state climatology, ridge logit (IPC-only, no-spatial, full), LightGBM; classifiers for Phase 3+ area status; an ordinal logit
          for the derived phase. Rolling-origin MAE: persistence <b>{mae('baseline_persistence')}</b>, ridge IPC-only {mae('ridge_logit_ipc_only')},
          LightGBM {mae('lightgbm_full')}, ridge full {mae('ridge_logit_full')}. <b>No covariate model beats persistence</b>, so persistence is
          the primary point forecast. The official IPC projection achieved MAE {fmtNum(bench?.mae, 3)} (n={bench?.n}) where available,
          better than any THARA model.</p>
        <h3>B · Bayesian hierarchical early warning</h3>
        <p>Logit-normal model of the Phase 3+ (and 4+) share with a persistence offset, locality effects nested in states, round shocks
          with an uncertain mean drift, a spatially structured (ICAR) shock for each round, and level-free covariates (spatial gradient,
          environment, conflict, displacement, markets). A forecast draws a new spatial field, so neighbouring localities’ errors are
          correlated and state or national totals carry honest uncertainty. Fitted by an exact Gibbs sampler (4 chains; split R-hat,
          Geweke z and effective sample size). Out-of-sample point MAE
          <Live model="model_b_bayes_phase3plus" metric="mae" /> is worse than persistence, but threshold probabilities are informative:
          Brier <Live model="model_b_bayes_phase3plus" metric="thr_brier" />, false-negative rate
          <Live model="model_b_bayes_phase3plus" metric="thr_false_negative_rate" />. It is used for <i>probabilities of crossing the
          20% threshold</i>, with prior-sensitivity analysis and explicit missing-evidence diagnostics.</p>
        <h3>C · Spatial dependence</h3>
        <p>Moran’s I (rook adjacency, permutation inference) of Phase 3+ share, of round-to-round change and of out-of-sample residuals.
          Local Moran’s I (LISA) maps where localities resemble their neighbours, with false-discovery-rate correction because 189 tests
          are run at once. Adjacency is not assumed to imply similarity; it is tested every round.</p>
        <h3>D · Environmental stress</h3>
        <p>Rainfall and NDVI deficits standardised against each locality’s own 2015–2022 distribution for the same calendar month,
          plus drought persistence; lag correlations with subsequent IPC change carry bootstrap confidence intervals. They are weak.</p>
        <h3>E · Food prices</h3>
        <p>National median retail prices, shown with a composition-adjusted index (market fixed effects) because markets join and leave
          the sample; naive, seasonal naive, damped ETS and SARIMA on log prices, compared by rolling-origin backtests at horizons 1–6;
          a model is used only if it beats the naive random walk. Intervals are conformal (empirical quantiles of past out-of-sample
          errors) when that was better calibrated in a sequential backtest. Reporting gaps are tested against local conflict. Inflation, anomaly z-scores and a cereal
          ration cost proxy (explicitly not an affordability measure, as no income data exist).</p>
        <h3>F · Displacement pressure</h3>
        <p>Descriptive locality indicators from IOM DTM: IDP share of baseline population, growth, receiving-pressure class and a
          percentile-rank vulnerability composite.</p>
        <h3>G · Allocation optimisation</h3>
        <p>Linear programs (HiGHS) maximising severity-weighted reach or max–min coverage under a budget, with dual-based and
          budget-perturbation sensitivity. All operational inputs are user assumptions.</p>
        <h3>H · Scenario simulation</h3>
        <p>Monte Carlo over the Model B posterior with common random numbers; shocks propagate only through estimated relationships.
          Assistance effects are user assumptions, reported separately.</p>
      </Card>

      <Card title="4 · Validation">
        <p>Time-based rolling origin by IPC round (minimum two training rounds) is the selection criterion; leave-one-state-out spatial
          holdout is reported for transfer. Metrics: MAE, RMSE, bias, interval coverage and width, Brier score, log loss,
          precision/recall/F1, false-negative rate, ROC-AUC, PR-AUC, ranked probability score, calibration tables. Intervals use
          temporal split-conformal residuals (Model A) or the posterior predictive (Model B). A model worse than its baseline is never
          presented as an improvement. False negatives — missing a deterioration — are reported for every classifier.</p>
      </Card>

      <Card title="5 · Ethics &amp; safety">
        <ul>
          <li>No personal or household-level data are collected or stored. Displacement and conflict data are aggregated to locality-month.</li>
          <li>Event-level conflict coordinates (ACLED connector) are discarded on ingestion; no facility-level or convoy information is used or shown.</li>
          <li>Optimisation hubs and access are hypothetical inputs; THARA does not expose locations of humanitarian operations.</li>
          <li>Model outputs carry their uncertainty, data completeness and a “not an IPC classification” label everywhere they appear.</li>
          <li>Outbound requests use a generic research User-Agent, respect rate limits and never send user information.</li>
        </ul>
      </Card>

      <Card title="6 · Key limitations">
        <ul>
          <li>Only six IPC rounds since 2021 at locality level; temporal learning is very limited and the 2023 war is a structural break.</li>
          <li>Markets in conflict areas go silent during the worst periods (gaps coincide with higher local conflict), and there is only one
            market per state; many localities have no recent price data (state-level proxies are labelled).</li>
          <li>Baseline population predates massive displacement; per-capita rates are distorted in receiving and origin areas.</li>
          <li>Conflict data (ACLED via HAPI) reflect reporting intensity as well as events.</li>
          <li>No current nutrition survey, no subnational mortality and no household survey data (only the 2018 S3M baseline, Nutrition Cluster planning caseloads and national modelled mortality rates): THARA cannot assess famine conditions.</li>
        </ul>
      </Card>
    </div>
  )
  const ar = (
    <div className="prose">
      <div className="page-head">
        <h1>البحث والمنهجية</h1>
        <p>كيف يجمع THARA البيانات ويعالجها وينمذجها، وما الذي تستطيع نماذجه فعله وما لا تستطيعه، والقواعد الأخلاقية التي يلتزم بها.
          الأرقام في هذه الصفحة تُقرأ مباشرة من سجلّ النماذج.</p>
      </div>
      <Notice kind="crit">THARA أداة بحثية لدعم القرار. لا يعرض مخرجات النماذج أبدًا على أنها تصنيف رسمي وفق التصنيف المرحلي المتكامل
        للأمن الغذائي (IPC)، ولا يعلن المجاعة أبدًا. التصنيفات الرسمية تصدر حصرًا عن IPC ولجنة مراجعة المجاعة التابعة له.</Notice>

      <Card title="1 · مبادئ البيانات">
        <ul>
          <li><b>بيانات حقيقية بمصدر موثّق بالكامل.</b> تسجّل كل مشاهدة مصدرها ورابطها الأصلي ووقت جلبها وتاريخ نشرها واللقطة
            ونسخة المعالجة، وتصنيفًا لـ<i>طبيعة البيانات</i>: مشاهَدة، تقييم/إسقاط رسمي، متوافق مع IPC (FEWS NET)، تقدير بالأقمار
            الصناعية، رقم تخطيطي، مشتق، تقدير نموذجي، أو سيناريو افتراضي.</li>
          <li><b>ثلاث طبقات.</b> خام (لقطات ثابتة لا تُعدَّل، بمجاميع تحقق وبيانات وصفية) ← معالَجة (مخطط موحّد للمشاهدات وجغرافيا
            منسَّقة) ← تحليلية (جداول المتغيرات ومخرجات النماذج).</li>
          <li><b>المفقود ليس صفرًا أبدًا.</b> تحتفظ القيم المفقودة بحالة فقدانها (<code>missing_in_source</code>،
            <code> not_analysed</code>، <code>partial_period</code>). مثال ذلك: إسقاطات IPC التي لم تصنّف إلا جزءًا من السكان تنشر
            أصفارًا للمناطق غير المشمولة؛ يخزّنها THARA على أنها <i>غير محلَّلة</i> ويعيد حساب النسب على السكان المصنَّفين.</li>
          <li><b>لا تعويض صامتًا للقيم المفقودة.</b> تستخدم النماذج مؤشرات صريحة للفقدان في كل مجال؛ ويبيّن كل تقدير مجالات
            المدخلات التي توفّرت وحالة رصد المحلية.</li>
          <li><b>احترام بيانات الاعتماد والقيود.</b> المصادر التي تتطلب تسجيلًا (واجهة IPC البرمجية، ACLED، NASA Earthdata) لها
            موصِّلات اختيارية تعمل بمتغيرات البيئة؛ لا تعمل أبدًا من دون بيانات اعتماد، ولا يُتحايَل على أي قيد.</li>
        </ul>
      </Card>

      <Card title="2 · الجغرافيا">
        <p>حدود OCHA COD-AB (الدولة، 18 ولاية إضافة إلى منطقة أبيي الإدارية، 189 محلية) مع بيانات السكان COD-PS لعام 2025. تُطابَق
          أسماء الأماكن في المصادر بالرمز الجغرافي (p-code)، ثم بالاسم المطبَّع المطابق تمامًا داخل الولاية، ثم بالمطابقة التقريبية داخل
          الولاية، ثم بأسماء بديلة منقّحة، ثم بجدول التقابل في HDX HAPI. مناطق IPC التي لا تمثّل محلية واحدة (مجموعات النازحين
          واللاجئين، والمناطق الحضرية الفرعية، والمجموعات متعددة المحليات) تبقى وحداتٍ مستقلة مع جدول لمكوّناتها. تُحدَّد مواقع أسواق
          برنامج الأغذية العالمي بطريقة النقطة داخل المضلّع. وتسجّل كل مطابقة الطريقة المستخدمة.</p>
      </Card>

      <Card title="3 · النماذج">
        <h3>A · التنبؤ بنتائج IPC (قبل 3 أشهر)</h3>
        <p>الأهداف هي النسب الرسمية في تحليلات IPC للفترة الحالية لكل محلية. تؤخَّر المتغيرات زمنيًا بحيث لا تُستخدم إلا المعلومات
          المتاحة في شهر الإصدار، مع تطبيق فترات تأخر النشر نفسها في التدريب والتنبؤ. النماذج المرشحة: الاستمرار، المتوسط
          المناخي للولاية، انحدار لوجستي بتنظيم ridge (بيانات IPC فقط، من دون المتغيرات المكانية، كامل)، LightGBM؛ ومصنِّفات لوضع
          المرحلة 3 فأعلى؛ وانحدار لوجستي ترتيبي للمرحلة المشتقة. متوسط الخطأ المطلق بالأصل المتحرك: الاستمرار <b>{mae('baseline_persistence')}</b>،
          ridge ببيانات IPC فقط {mae('ridge_logit_ipc_only')}، LightGBM {mae('lightgbm_full')}، ridge الكامل {mae('ridge_logit_full')}.
          <b> لا يتفوّق أي نموذج بمتغيرات مفسِّرة على الاستمرار</b>، لذا فالاستمرار هو التنبؤ النقطي الأساسي. وحقق الإسقاط الرسمي لـIPC
          متوسط خطأ {fmtNum(bench?.mae, 3)} (n={bench?.n}) حيثما توفّر، وهو أفضل من أي نموذج في THARA.</p>
        <h3>B · الإنذار المبكر البايزي الهرمي</h3>
        <p>نموذج لوجستي-طبيعي لنسبة السكان في المرحلة 3 فأعلى (و4 فأعلى) مع إزاحة الاستمرار، وآثار للمحليات متداخلة ضمن الولايات،
          وصدمات للجولات بانحراف متوسط غير مؤكد، وصدمة مكانية مهيكلة (ICAR) لكل جولة، ومتغيرات مفسِّرة لا تعتمد على المستوى (التدرّج
          المكاني، البيئة، النزاع، النزوح، الأسواق). يسحب التنبؤ حقلًا مكانيًا جديدًا، فتترابط أخطاء المحليات المتجاورة وتحمل المجاميع
          على مستوى الولاية والدولة عدم يقين صادقًا. يُقدَّر بمعاينة جيبس دقيقة (4 سلاسل؛ R-hat المجزّأ، وإحصاء جيويكي z، وحجم العيّنة
          الفعّال). متوسط الخطأ المطلق للتقدير النقطي خارج العيّنة <Live model="model_b_bayes_phase3plus" metric="mae" /> أسوأ من
          الاستمرار، لكن احتمالات تجاوز العتبة مفيدة: مقياس براير <Live model="model_b_bayes_phase3plus" metric="thr_brier" />،
          ومعدل السلبيات الكاذبة <Live model="model_b_bayes_phase3plus" metric="thr_false_negative_rate" />. يُستخدم
          لـ<i>احتمالات تجاوز عتبة 20%</i>، مع تحليل للحساسية تجاه التوزيعات المسبقة وتشخيص صريح للأدلة المفقودة.</p>
        <h3>C · الاعتماد المكاني</h3>
        <p>مؤشر موران (تجاور بالحدود المشتركة، استدلال بالتبديل) لنسبة المرحلة 3 فأعلى، وللتغيّر بين الجولات، ولبواقي التنبؤ خارج
          العيّنة. ويحدد مؤشر موران المحلي (LISA) أين تشبه المحليات جيرانها، مع تصحيح لمعدل الاكتشاف الكاذب لأن 189 اختبارًا تُجرى في
          آن واحد. لا يُفترض أن التجاور يعني التشابه؛ بل يُختبر في كل جولة.</p>
        <h3>D · الإجهاد البيئي</h3>
        <p>عجز الأمطار ومؤشر الغطاء النباتي معياريًّا مقارنةً بتوزيع كل محلية نفسها للفترة 2015–2022 في الشهر نفسه من السنة،
          إضافة إلى استمرار الجفاف؛ وتحمل الارتباطات المتأخرة مع تغيّر IPC اللاحق فترات ثقة بطريقة البوتستراب. وهي ارتباطات ضعيفة.</p>
        <h3>E · أسعار الغذاء</h3>
        <p>الوسيط الوطني لأسعار التجزئة، يُعرض مع مؤشر معدَّل لتغيّر تركيبة الأسواق (آثار ثابتة للأسواق) لأن الأسواق تدخل العيّنة
          وتخرج منها؛ ونماذج ساذجة، وساذجة موسمية، وETS مخمَّد، وSARIMA على لوغاريتم الأسعار، تُقارَن باختبارات رجعية بأصل متحرك
          عند آفاق من 1 إلى 6 أشهر؛ ولا يُستخدم نموذج إلا إذا تفوّق على المسار العشوائي الساذج. فترات التنبؤ مطابِقة (conformal: مئينات
          تجريبية لأخطاء سابقة خارج العيّنة) حين كانت أفضل معايرةً في اختبار رجعي متتابع. وتُختبر فجوات الإبلاغ مقابل النزاع المحلي.
          ويشمل ذلك التضخم ودرجات الشذوذ المعيارية ومؤشرًا تقريبيًا لكلفة حصة الحبوب (وهو صراحةً ليس مقياسًا للقدرة على تحمّل
          التكاليف، إذ لا تتوفر بيانات عن الدخل).</p>
        <h3>F · ضغط النزوح</h3>
        <p>مؤشرات وصفية للمحليات من مصفوفة تتبّع النزوح التابعة للمنظمة الدولية للهجرة: نسبة النازحين إلى السكان الأساسيين، ونموّها،
          وفئة ضغط الاستقبال، ومؤشر مركّب للهشاشة قائم على الرتب المئينية.</p>
        <h3>G · تحسين التوزيع</h3>
        <p>برامج خطية (HiGHS) تعظّم الوصول المرجَّح بالشدّة أو أدنى تغطية ممكنة ضمن ميزانية محددة، مع تحليل حساسية قائم على
          المتغيرات الثنائية (dual) وعلى تغيير الميزانية. جميع المدخلات التشغيلية افتراضات يحددها المستخدم.</p>
        <h3>H · محاكاة السيناريوهات</h3>
        <p>محاكاة مونت كارلو على التوزيع اللاحق للنموذج B بأرقام عشوائية مشتركة؛ لا تنتقل الصدمات إلا عبر العلاقات المقدَّرة.
          آثار المساعدات افتراضات يحددها المستخدم، وتُعرض منفصلة.</p>
      </Card>

      <Card title="4 · التحقق">
        <p>معيار الاختيار هو التقييم الزمني بأصل متحرك حسب جولات IPC (جولتا تدريب على الأقل)؛ ويُعرض كذلك الاستبعاد المكاني لولاية
          واحدة لقياس قابلية النقل. المقاييس: متوسط الخطأ المطلق، وجذر متوسط مربع الخطأ، والتحيّز، وتغطية الفترات وعرضها، ومقياس براير،
          والخسارة اللوغاريتمية، والدقة/الاستدعاء/F1، ومعدل السلبيات الكاذبة، وROC-AUC، وPR-AUC، ومقياس الاحتمال المرتَّب، وجداول
          المعايرة. تستخدم الفترات بواقي مطابِقة بتقسيم زمني (النموذج A) أو التوزيع التنبؤي اللاحق (النموذج B). لا يُقدَّم أبدًا نموذج
          أسوأ من خط أساسه على أنه تحسين. وتُعرض السلبيات الكاذبة (أي إغفال تدهورٍ ما) لكل مصنِّف.</p>
      </Card>

      <Card title="5 · الأخلاقيات والسلامة">
        <ul>
          <li>لا تُجمع أو تُخزَّن أي بيانات شخصية أو على مستوى الأسر. تُجمَّع بيانات النزوح والنزاع على مستوى المحلية والشهر.</li>
          <li>تُحذف إحداثيات أحداث النزاع الفردية (موصِّل ACLED) عند الإدخال؛ ولا تُستخدم أو تُعرض أي معلومات على مستوى المرافق أو القوافل.</li>
          <li>مراكز التوزيع وإمكانية الوصول في التحسين مدخلات افتراضية؛ ولا يكشف THARA مواقع العمليات الإنسانية.</li>
          <li>تحمل مخرجات النماذج عدم يقينها واكتمال بياناتها وعبارة «ليس تصنيفًا وفق IPC» أينما ظهرت.</li>
          <li>تستخدم الطلبات الصادرة معرّف وكيل بحثيًا عامًّا، وتحترم حدود معدّل الطلبات، ولا ترسل أي معلومات عن المستخدم.</li>
        </ul>
      </Card>

      <Card title="6 · أهم القيود">
        <ul>
          <li>ست جولات فقط من IPC منذ 2021 على مستوى المحليات؛ التعلّم الزمني محدود جدًا، وحرب 2023 انقطاع هيكلي.</li>
          <li>تتوقف الأسواق في مناطق النزاع عن الإبلاغ في أسوأ الفترات (تتزامن الفجوات مع ارتفاع النزاع المحلي)، ولا يوجد إلا سوق
            واحد لكل ولاية؛ كثير من المحليات بلا بيانات أسعار حديثة (والبدائل على مستوى الولاية موسومة بذلك).</li>
          <li>بيانات السكان الأساسية سابقة للنزوح الواسع؛ فالمعدلات للفرد مشوَّهة في مناطق الاستقبال ومناطق المنشأ.</li>
          <li>تعكس بيانات النزاع (ACLED عبر HAPI) كثافة الإبلاغ كما تعكس الأحداث.</li>
          <li>لا توجد مسوح حديثة للتغذية ولا بيانات عن الوفيات دون المستوى الوطني ولا مسوح للأسر (بل خط أساس مسح S3M لعام 2018، وأعداد الحالات التخطيطية لقطاع التغذية، ومعدلات وفيات وطنية مقدَّرة بالنماذج فقط): لا يستطيع THARA تقييم ظروف المجاعة.</li>
        </ul>
      </Card>
    </div>
  )
  return lang === 'ar' ? ar : en
}

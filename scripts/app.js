(()=>{
'use strict';
const $=id=>document.getElementById(id);
const clean=s=>String(s??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const href=s=>/^https:\/\/[\w.\-]+(?:[/:?#]|$)/i.test(String(s))?clean(s):'#';
const today=()=>{let d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')};
const when=s=>s?new Date(s+'T12:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'}):'';
const STORE='career_watch_live_v1';let saved={entries:{},notes:'',setup:[]};try{let x=JSON.parse(localStorage.getItem(STORE)||'null');if(x&&typeof x==='object')saved={...saved,...x}}catch(e){}
if(!Object.prototype.hasOwnProperty.call(saved.entries,'job:accor-ref5862w')) saved.entries['job:accor-ref5862w']={applied:true,stage:'Applied',ref:'REF5862W'};
if(saved.entries['job:accor-ref5862w']&&!saved.entries['job:accor-ref5862w'].ref)saved.entries['job:accor-ref5862w'].ref='REF5862W';
// Preserve the submitted Amazon application alongside existing tracked roles.
const amazonApplicationJob={"id":"amazon-2027-financial-analyst-intern-ww-ops-finance-cf-support","company":"Amazon","title":"2027 Financial Analyst Intern, WW Ops Finance-CF Support","url":"https://www.amazon.jobs/en/jobs/10615306/2027-financial-analyst-intern","location":"Dubai, UAE","programme":"Internship","deadline":"","publishedAt":"","source":"curated","status":"verify_on_employer_site","note":"Application recorded; current vacancy status and deadline unverified.","eligibilityFlags":[],"description":"","sourceKey":""};
if(!STATIC_JOBS.some(j=>j.id===amazonApplicationJob.id)) STATIC_JOBS.push(amazonApplicationJob);
if(!Object.prototype.hasOwnProperty.call(saved.entries,'job:'+amazonApplicationJob.id)) saved.entries['job:'+amazonApplicationJob.id]={applied:true,stage:'Applied',date:'2026-12-06'};
const visaApplicationJob={"id":"visa-ref086788w","company":"Visa","title":"Consulting Intern (For Current Students, graduating in Dec 2027 or Spring 2028)","url":"https://www.visa.com/en-ae/careers","location":"Dubai, UAE","programme":"Summer internship 2027","deadline":"","publishedAt":"","source":"curated","status":"verify_on_employer_site","note":"REF086788W. Visa Consulting & Analytics; June–August 2027. Direct employer job URL not confirmed.","eligibilityFlags":[],"description":"","sourceKey":""};
if(!STATIC_JOBS.some(j=>j.id===visaApplicationJob.id)) STATIC_JOBS.push(visaApplicationJob);
if(!Object.prototype.hasOwnProperty.call(saved.entries,'job:'+visaApplicationJob.id)) saved.entries['job:'+visaApplicationJob.id]={applied:true,stage:'Applied',ref:'REF086788W',date:'2026-12-10'};
if(saved.entries['job:'+visaApplicationJob.id]?.applied&&!saved.entries['job:'+visaApplicationJob.id].date)saved.entries['job:'+visaApplicationJob.id].date='2026-12-10';
let companies=STATIC_COMPANIES,jobs=STATIC_JOBS,meta=STATIC_META,coverage=STATIC_COVERAGE,showAll=false;
const lastVisitAt=saved.lastVisitAt||'';
saved.lastVisitAt=new Date().toISOString();
const newSince=job=>!!(lastVisitAt && job.firstSeenAt && Date.parse(job.firstSeenAt)>Date.parse(lastVisitAt));
const addedThisWeek=job=>{
 const since=publishedDate(job);
 if(!since)return false;
 const instant=Date.parse(since+'T00:00:00Z');
 const delta=Date.parse(today()+'T00:00:00Z')-instant;
 return Number.isFinite(instant)&&delta>=0&&delta<7*86400000;
};
const daysUntil=d=>{if(!d)return Infinity;const date=new Date(d+'T12:00:00');return Math.ceil((date-new Date(today()+'T12:00:00'))/(86400000))};
const verifiedDeadline=j=>j.deadline&&j.deadlineSource&&(/employer/i).test(j.deadlineSource)?j.deadline:'';
const archiveReason=j=>{
 const d=verifiedDeadline(j);
 if(d&&d<today())return 'Recorded deadline passed: '+when(d)+'. Recheck official portal if it reopens.';
 if(j.status==='not_in_latest_feed')return 'No longer in last successful feed; closure not independently established.';
 return '';
};
const isArchived=j=>!!archiveReason(j);
const monitoringFor=name=>(coverage.rows||[]).find(r=>r.company===name)||null;
const monitoringBadge=name=>{
 const st=monitoringFor(name)?.monitoringStatus||'not_configured';
 const labels={verified_feed:'Feed checked',partial_feed:'Partial coverage',failed:'Feed failed',not_configured:'Not auto-monitored',awaiting_first_scan:'Unverified'};
 return '<span class="pill '+(st==='verified_feed'?'good':st==='failed'||st==='partial_feed'?'warn':'line')+'">'+clean(labels[st]||'Unverified')+'</span>';
};

const feedFresh=j=>{let a=(meta.sources||[]).find(s=>j.sourceKey?s.sourceKey===j.sourceKey:!s.sourceKey&&s.company===j.sourceBoard);return !!(a&&a.status==='ok'&&j.lastSeenAt&&j.lastSeenAt===a.checkedAt)};
const feedPartial=j=>{let a=(meta.sources||[]).find(s=>j.sourceKey?s.sourceKey===j.sourceKey:!s.sourceKey&&s.company===j.sourceBoard);return !!(a&&a.status==='partial'&&j.lastSeenAt&&j.lastSeenAt===a.checkedAt)};
const roleSignals=j=>{const t=(j.title||'').toLowerCase();return {
 intern:roleType(j)==='intern'||/graduate|campus/.test(t),
 senior:/\b(director|principal|vice president|vp|senior|lead|head of)\b/.test(t),
 mba:/\bmba\b/.test(t),
 national:/uae national|emirati|emiratization|emiratisation/.test(t),
 onlyNational:/uae nationals? only|emiratis? only|emiratization|emiratisation|uae nationality required/i.test(t+' '+(j.eligibilityFlags||[]).join(' ')),
 priorIntake:(t.match(/\b20\d{2}\b/g)||[]).some(y=>Number(y)<new Date().getFullYear())&&!(t.match(/\b20\d{2}\b/g)||[]).some(y=>Number(y)>=new Date().getFullYear()),
 quant:/quant|systematic|algorithmic|trader/.test(t),
 commercial:/sales|business development|client service|customer success/.test(t)&&!/sales.{0,12}trading|institutional sales|investment sales|mea sales/i.test(t),
 strong:/investment|financial|finance|analyst|strategy|consult|credit|risk|portfolio|capital markets|banking|deals|valuation|research|treasury/.test(t),
 uae:/dubai|abu dhabi|united arab emirates|\buae\b|\bdifc\b/i.test(j.location||'')
}};

function persist(){try{localStorage.setItem(STORE,JSON.stringify(saved))}catch(e){$('notesSaved').textContent='Browser storage unavailable; use backup export.'}}
function entry(k){return saved.entries[k]||(saved.entries[k]={})}
function kjob(job){return 'job:'+job.id}
function kcompany(i){return 'firm:'+companies[i].id}
function reviewDate(i){let d=new Date();d.setDate(d.getDate()+(i%7));return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')}
function isDue(c,i){let x=entry(kcompany(i));return !x.applied&&(x.check||reviewDate(i))<=today()}
function datePill(job){const x=entry(kjob(job));const date=verifiedDeadline(job),custom=x.deadline;
 let s=date?`<span class="pill ${date<today()?'warn':'good'}">${date<today()?'Published deadline passed':'Published deadline'}: ${clean(when(date))}</span>`:'<span class="pill line">Employer deadline not available</span>';
 if(custom)s+=`<span class="pill">My reminder: ${clean(when(custom))}</span>`;
 if(job.deadlineChangedAt)s+=`<span class="pill warn">Published deadline changed · recheck</span>`;
 return s;}
function roleType(job){return String(job.programme||'').toLowerCase().includes('intern')||/spring|summer|off-cycle/i.test(job.programme||'')?'intern':'full'}
function jobTrack(job){let k=kjob(job),x=entry(k),safe=clean(k);return `<div class="track"><label class="fieldlabel">Application stage<select data-key="${safe}" data-field="stage">${['To review','Preparing','Applied','Screening','Online assessment invited','Online assessment completed','HireVue / PRVI invited','HireVue / PRVI completed','Assessment','Interview','Round 1 scheduled','Round 1 completed','Round 2 scheduled','Round 2 completed','Round 3 scheduled','Round 3 completed','Case / modelling test scheduled','Case / modelling test completed','Assessment centre scheduled','Assessment centre completed','Superday scheduled','Superday completed','Final interview scheduled','Final interview completed','Awaiting decision','Offer','Offer accepted','Offer declined','Rejected','Withdrawn','Closed'].map(s=>`<option ${x.stage===s?'selected':''}>${s}</option>`).join('')}</select></label><label class="fieldlabel">Date applied<input type="date" data-key="${safe}" data-field="date" value="${clean(x.date||'')}"></label><label class="fieldlabel">Follow-up date<input type="date" data-key="${safe}" data-field="followdate" value="${clean(x.followdate||'')}"></label><label class="fieldlabel">Personal deadline override<input type="date" data-key="${safe}" data-field="deadline" value="${clean(x.deadline||'')}"></label><label class="fieldlabel">Application / job ID<input type="text" data-key="${safe}" data-field="ref" value="${clean(x.ref||'')}" placeholder="Paste requisition ID"></label><label class="fieldlabel">Recruiter / contact<input type="text" data-key="${safe}" data-field="recruiter" value="${clean(x.recruiter||'')}" placeholder="Name or email"></label></div><label class="fieldlabel">Process notes<textarea data-key="${safe}" data-field="notes" placeholder="Screening → online assessment → case/interview → offer; record what happened and next step">${clean(x.notes||'')}</textarea></label>`}

/* Personal career-fit assessment: transparent heuristics, not hiring probabilities. */
function careerPriority(job){
 const title=String(job.title||'').toLowerCase(),company=String(job.company||'').toLowerCase();
 const desc=String(job.description||'').toLowerCase(),flags=(job.eligibilityFlags||[]).join(' ').toLowerCase();
 const text=title+' '+desc;
 let score=35,reasons=[],gaps=[];
 const add=(n,why)=>{score+=n;reasons.push(why)};
 if(/capital advisor|investment bank|financial restructur|corporate finance|m&a|mergers|transaction advisor|valuation/.test(text))add(27,'Direct exposure to transactions, valuation or corporate finance aligns with your deal-side goal.');
 else if(/strateg|management consult|associate consultant/.test(title))add(27,'Strategy consulting is a primary career track alongside investment banking.');
 else if(/relationship analyst|corporate bank|coverage|credit analyst|client service/.test(title))add(21,'Your corporate financing, relationship management and credit experience is transferable.');
 else if(/investment analyst|research analyst|portfolio analyst/.test(title))add(17,'Investment analysis is relevant, though your direct investment experience is limited.');
 if(/fti consulting/.test(company)&&/capital advisor/.test(title))add(12,'FTI Capital Advisors is a particularly strong route toward investment banking.');
 if(/wellington/.test(company)&&/relationship analyst/.test(title))add(13,'Your client coverage and relationship-management experience closely matches the role.');
 if(/teneo/.test(company)&&/associate consultant/.test(title))add(12,'Your business degree and client-facing work offer a credible entry point.');
 if(/intern|graduate|analyst|associate consultant|relationship analyst/.test(title))add(10,'Career stage is broadly compatible with your early-career profile.');
 if(/manager|director|partner|portfolio manager|principal|head of/.test(title)&&!/relationship manager/.test(title)){score-=48;gaps.push('Likely seniority mismatch; check required years of experience.')}
 if(/mba intern|mba student|mba required/.test(text)){score-=45;gaps.push('MBA-specific role; a Master of Applied Finance is not an MBA.')}
 if(/emiratization|emiratisation|uae nationals? only|emiratis? only/.test(title+' '+flags)){score-=60;gaps.push('UAE-nationals-only vacancy; not eligible without UAE citizenship.')}
 else if(/uae nationals? preferred/.test(title+' '+flags)){score-=5;gaps.push('UAE nationals are preferred; check whether other applicants are considered.')}
 if(/graduat(?:ion|ing).*2028|penultimate.year/.test(text)){score-=20;gaps.push('Check the exact graduation-year requirement before preparing an application.')}
 if(/cubist portfolio manager/.test(title)){score-=35;gaps.push('Portfolio-manager experience requirements are unlikely to match.')}
 if(/commercial|sales executive|business development/.test(title)){score-=18;gaps.push('Commercial focus offers less direct progression into investment banking or consulting.')}
 if(/financial restructur|capital advisor|corporate finance|investment bank|valuation/.test(text))gaps.push('Strengthen three-statement modelling, valuation and transaction interview preparation.');
 if(/consult/.test(title))gaps.push('Prepare structured case interviews and commercial problem solving.');
 if(/relationship analyst/.test(title))gaps.push('Build familiarity with institutional asset management products and client reporting.');
 if(!reasons.length)reasons.push('Some finance-sector relevance, but the description does not establish a strong role-specific match.');
 const d=verifiedDeadline(job);if(d&&daysUntil(d)<0){score-=35;gaps.unshift('Published application deadline has passed; verify whether applications are still accepted.')}
 const level=score>=75?'Top priority':score>=55?'High priority':score>=35?'Selective':'Low priority';
 return {score:Math.max(0,Math.min(100,score)),level,why:reasons.slice(0,3),gaps:gaps.slice(0,3),caveat:'Rule-based career fit, not an offer probability. Confirm eligibility against the full official job description.'};
}
function priorityPanel(job){
 const x=entry(kjob(job)),assessment=window.CareerCV?window.CareerCV.panel(job,clean):'<strong>CV matching unavailable</strong>';
 return '<section class="priorityPanel">'+assessment+
 '<label class="small" for="priority-note-'+clean(job.id)+'">My assessment / comments</label>'+
 '<textarea id="priority-note-'+clean(job.id)+'" data-key="'+clean(kjob(job))+'" data-field="priorityNote" rows="2" placeholder="Role fit, questions, follow-up actions">'+clean(x.priorityNote||'')+'</textarea></section>';
}

function jobCard(job,compact=false){
 const x=entry(kjob(job)),feed=['ashby','greenhouse','workday','smartrecruiters','oracle'].includes(job.source);
 const available=job.status==='active'&&feed&&feedFresh(job);
 const status=job.status==='not_in_latest_feed'?'Not in latest feed':available?'Recently feed-listed':feedPartial(job)?'Recently found · partial scan':feed?'Feed listing · verify':'Reference link · verify';
 const published=verifiedDeadline(job),old=isArchived(job),match=window.CareerCV&&window.CareerCV.ready()?window.CareerCV.score(job):null;
 const scoreTag=match?(match.score!==null?'<span class="pill '+(match.score>=75?'good':match.score<45?'warn':'')+'">CV fit '+match.score+'/100</span>':match.state==='eligibility_check'?'<span class="pill warn">Eligibility check</span>':''):'';
 const deadline=published?'<span class="pill '+(published<today()?'warn':'')+'">Deadline '+clean(when(published))+'</span>':'';
 const stage=x.stage&&x.stage!=='To review'?'<span class="pill">'+clean(x.stage)+'</span>':'';
 const added=addedThisWeek(job)&&!old?'<span class="pill good">Published this week</span>':'';
 const oldTag=old?'<span class="pill warn">Archived · verify reopening</span>':'';
 return '<article class="listitem cvJobCard"><div class="jobrow"><div class="jobInfo"><div class="jobtitle">'+clean(job.title)+'</div>'+
 '<div class="jobmeta">'+clean(job.company)+' · '+clean(job.location||'Location not specified')+'</div>'+
 '<div class="pills"><span class="pill">'+clean(job.programme||'Role')+'</span><span class="pill '+(available&&!old?'good':'line')+'">'+clean(status)+'</span>'+'<span class="pill tier'+roleTier(job)+'">Role tier '+roleTier(job)+'</span><span class="pill">'+clean(intake(job)[1])+'</span>'+oldTag+added+scoreTag+deadline+stage+'</div></div>'+
 '<div class="jobactions"><a class="btn primary" href="'+href(job.url)+'" target="_blank" rel="noopener">Official posting ↗</a>'+
 '<label class="checklabel"><input type="checkbox" data-key="'+clean(kjob(job))+'" data-field="applied" '+(x.applied?'checked':'')+'> Applied</label></div></div>'+
 '<details class="roleDetails"><summary>CV match, requirements & application notes</summary>'+
 (old?'<p class="jobflag">'+clean(archiveReason(job))+'</p>':'')+priorityPanel(job)+
 (job.eligibilityFlags?.length?'<p class="jobflag"><b>Eligibility to verify:</b> '+clean(job.eligibilityFlags.join(' · '))+'</p>':'')+
 (job.note?'<p class="small"><b>Source note:</b> '+clean(job.note)+'</p>':'')+
 (job.guidance?'<p class="small"><b>Application guidance:</b> '+clean((job.guidance.showcase||[]).join(' · '))+'</p>':'')+
 jobTrack(job)+'</details></article>';
}

function firmClass(c){
 const n=c.name.toLowerCase(),g=c.category;
 if(/^(bank of america|barclays|citi|deutsche bank|goldman sachs|jpmorgan chase|morgan stanley|ubs)$/.test(n))return ['BB · Bulge bracket',1];
 if(/^(evercore|houlihan lokey|lazard|moelis & company|perella weinberg|pjt partners|rothschild & co)$/.test(n))return ['EB · Elite advisory',1];
 if(/^(mckinsey & company|boston consulting group|bain & company)$/.test(n))return ['MBB · Strategy',1];
 if(/^(roland berger|oliver wyman|strategy&|kearney|ey-parthenon|arthur d. little|l.e.k. consulting|simon-kucher|accenture strategy)$/.test(n))return ['Strategy consulting',1];
 if(/^(fti consulting|fti capital advisors)$/.test(n))return ['Capital advisory / consulting',1];
 if(/^(deloitte deals|kpmg deal advisory|pwc deals)$/.test(n))return ['Big Four Deals',2];
 if(/^(alvarez & marsal|alixpartners|kroll|bdo|grant thornton|teneo)$/.test(n))return ['Financial advisory',2];
 if(n==='jefferies')return ['Independent investment bank',1];
 if(g==='Investment banking')return ['Investment bank',2];
 if(g==='Global & corporate banking')return ['CIB / Corporate banking',2];
 if(g==='Private equity & credit')return ['PE / Private credit',2];
 if(g==='Consulting & deals')return [n==='protiviti'?'Risk / Transaction advisory':'Management / Specialist consulting',/mercer|ibm|capgemini|publicis|gartner/.test(n)?4:3];
 if(g==='Asset management')return ['AM · Asset management',3];
 if(g==='Hedge funds')return ['HF · Hedge fund',3];
 if(g==='Private banking & wealth')return ['PB / Wealth management',3];
 return ['Research / Data / Ratings',3];
}
function intake(j){
 const raw=String(j.startDate||j.start_date||'');
 if(/^2027-0[34]/.test(raw))return ['target','March–April 2027'];
 if(/^2027-0[12]/.test(raw))return ['early','Earlier start · check availability'];
 if(/^2027-0[56]/.test(raw))return ['summer','May–June 2027 · high priority'];
 if(/^2027-0[78]/.test(raw))return ['summer','July–August 2027 · high priority'];
 if(/^2027-(09|1[012])/.test(raw))return ['later','Later 2027 intake'];
 const t=(j.title+' '+(j.programme||'')).toLowerCase();
 if(/march|april/.test(t)&&/2027/.test(t))return ['target','March–April signal · verify'];
 if(/summer/.test(t)&&/2027/.test(t))return ['summer','Summer 2027 · verify start'];
 if(/autumn|fall/.test(t)&&/2027/.test(t))return ['later','Later intake signal · verify'];
 return ['unknown','Start date unconfirmed'];
}
function careerTrackFor(j){
 const t=(j.title||'').toLowerCase(),c=companies.find(x=>x.name===j.company);
 if(/strategic communications|public relations|marketing|communications consultant/.test(t))return 'other';
 if(/investment bank|capital advisor|mergers|m&a|equity capital markets|debt capital markets|leveraged finance/.test(t))return 'ib';
 if(/corporate bank|structured finance|credit analyst|transaction advisory|transaction services|due diligence|valuation|restructur|corporate finance|project finance|financial advisory/.test(t))return 'finance';
 if(/strategy|management consult|associate consultant|business analyst|consultant|associate|analyst/.test(t)&&c&&/MBB|Strategy consulting/.test(firmClass(c)[0]))return 'strategy';
 if(/strategy consult|strategic transformation|strategy & transformation|corporate strategy/.test(t))return 'strategy';
 if(c&&c.category==='Investment banking'&&/analyst|intern|associate/.test(t)&&!/sales|trading|wealth|risk|compliance|operations|technology|engineer|audit|human resources/.test(t))return 'ib';
 return 'other';
}
function targetScore(j){
 const p=careerPriority(j),r=roleSignals(j),t=intake(j)[0],x=entry(kjob(j));
 if(r.onlyNational||r.priorIntake||isArchived(j))return -100;
 let v=p.score+(['ib','strategy'].includes(careerTrackFor(j))?12:0)+(t==='target'||t==='summer'?25:t==='later'?-15:t==='early'?-8:0);
 if(r.senior||r.mba)v-=35;
 if(x.applied)v-=40;
 if(!r.uae)v-=12;
 if(/\b(compliance|internal audit|cybersecurity|public relations|strategic communications|marketing|software engineer|recruiter)\b/i.test(j.title))v-=45;
 const d=daysUntil(verifiedDeadline(j));if(d>=0&&d<=7)v+=8;
 return v;
}
function roleTier(j){const p=careerPriority(j).score;return p>=72?1:p>=55?2:p>=35?3:4}


const logoDomains={'Addepar':'addepar.com','Barclays':'barclays.com','Citi':'citi.com','FTI Consulting':'fticonsulting.com','FTI Capital Advisors':'fticapitaladvisors.com','MUFG':'mufg.jp','Point72':'point72.com','Roland Berger':'rolandberger.com','Teneo':'teneo.com','Bank of America':'bankofamerica.com','Boston Consulting Group':'bcg.com','Capgemini':'capgemini.com','Capgemini Invent':'capgemini.com','Fidelity International':'fidelityinternational.com','Goldman Sachs':'goldmansachs.com','Grant Thornton':'grantthornton.global','Houlihan Lokey':'hl.com','JPMorgan Chase':'jpmorganchase.com','JPMorgan':'jpmorgan.com','Jefferies':'jefferies.com','Julius Baer':'juliusbaer.com','Kearney':'kearney.com','Lazard':'lazard.com','McKinsey & Company':'mckinsey.com','Morgan Stanley':'morganstanley.com','PwC Consulting':'pwc.com','PwC Deals':'pwc.com','Schonfeld Strategic Advisors':'schonfeld.com','Standard Chartered':'sc.com','Wellington Management':'wellington.com','UBS':'ubs.com','Deutsche Bank':'db.com','HSBC':'hsbc.com','Crédit Agricole CIB':'ca-cib.com','Mirabaud':'mirabaud.com','Schroders':'schroders.com','EY-Parthenon':'ey.com','Bain & Company':'bain.com','Strategy&':'strategyand.pwc.com','Oliver Wyman':'oliverwyman.com','Deloitte Deals':'deloitte.com','KPMG Deal Advisory':'kpmg.com','Alvarez & Marsal':'alvarezandmarsal.com','Evercore':'evercore.com','Moelis & Company':'moelis.com','Rothschild & Co':'rothschildandco.com'};
function brandLogo(name){
 if(/^MUFG(?:\s|$)/i.test(name))return "<span class=\"employerLogo\" aria-hidden=\"true\"><svg viewBox=\"0 0 40 40\" width=\"30\" height=\"30\"><circle cx=\"20\" cy=\"20\" r=\"15\" fill=\"none\" stroke=\"#d71920\" stroke-width=\"5\"/><circle cx=\"20\" cy=\"20\" r=\"7\" fill=\"#d71920\"/></svg></span>";
 const c=companies.find(z=>z.name===name);let domain=logoDomains[name]||'';
 if(!domain&&c?.url){try{const h=new URL(c.url).hostname.replace(/^www\./,'');if(!/workdayjobs|greenhouse|ashbyhq|smartrecruiters|tal\.net|linkedin|successfactors|oraclecloud|icims|taleo|myworkday|eightfold/.test(h))domain=h}catch(_){}}
 return '<span class="employerLogo" aria-hidden="true"><span>'+avatar(name)+'</span>'+(domain?'<img src="https://www.google.com/s2/favicons?domain='+encodeURIComponent(domain)+'&amp;sz=64" alt="" width="30" height="30" loading="lazy" decoding="async" referrerpolicy="no-referrer">':'')+'</span>';
}
function detectedAt(j){return j.firstSeenAt||j.firstSeen||''}
function detectedLabel(j){const raw=detectedAt(j);if(!raw)return 'Not recorded';if(raw.length===10)return when(raw);const d=Date.parse(raw);if(!Number.isFinite(d))return 'Not recorded';const h=Math.floor((Date.now()-d)/3600000);if(h>=0&&h<1)return '<1h ago';if(h>=1&&h<24)return h+'h ago';if(h>=24&&h<168)return Math.floor(h/24)+'d ago';return when(new Date(d).toISOString().slice(0,10))}
function contractLabel(j){const t=(j.title+' '+(j.programme||'')).toLowerCase();return /off.?cycle/.test(t)?'Off-cycle':/summer/.test(t)?'Summer':/spring/.test(t)?'Spring':/graduate|rotational/.test(t)?'Graduate':/intern/.test(t)?'Internship':j.programme||'Full-time / other'}
function divisionLabel(j){const k=careerTrackFor(j),c=companies.find(z=>z.name===j.company);return j.division||({ib:'Investment banking',strategy:'Strategy consulting',finance:'Corporate finance & deals',other:c?.category||'Other'})[k]}
function publishedDate(j){
 const d=String(j.publishedAt||'').slice(0,10);
 if(!/^\d{4}-\d{2}-\d{2}$/.test(d))return '';
 const v=new Date(d+'T00:00:00Z');
 return Number.isFinite(v.getTime())&&v.toISOString().slice(0,10)===d?d:'';
}
function roleTable(list,scope){
 if(!list.length)return '<div class="empty">No matching job links. Adjust your filters or check employer portals.</div>';
 const body=list.map(j=>{
  const x=entry(kjob(j)),c=companies.find(z=>z.name===j.company),fc=c?firmClass(c):['Unclassified',4],d=verifiedDeadline(j),days=daysUntil(d),old=isArchived(j),newly=addedThisWeek(j)&&!old,match=window.CareerCV&&window.CareerCV.ready()?window.CareerCV.score(j):null;
  const status=old?'Archived':feedFresh(j)?'Feed-listed':feedPartial(j)?'Partial feed · verify':'Verify listing',posted=publishedDate(j),external=/corroborated external/i.test(j.publicationDateSource||'');
  const place=String(j.location||'Not confirmed').replace(/Dubai International Financial Centre, Dubai/g,'Dubai, DIFC');
  const start=intake(j)[1];
  return '<tr class="roleTableRow'+(newly?' recentRow':'')+'"><td class="publishedCell" data-label="Published">'+(posted?'<time datetime="'+clean(posted)+'" title="'+clean(j.publicationDateSource||'Recorded posting date; verify on official listing')+'">'+clean(when(posted))+'</time>'+(external?'<small>Reported · verify</small>':''):'<span class="dateUnknown">Not confirmed</span>')+(newly?'<span class="newRoleLabel" title="Published within the last seven calendar days">NEW</span>':'')+'<small class="detectedNote" title="Tracker discovery date">Detected '+clean(detectedLabel(j))+'</small></td><td class="companyCell" data-label="Company"><div class="tableEmployer">'+brandLogo(j.company)+'<div><strong>'+clean(j.company)+'</strong><small>'+clean(fc[0])+'</small></div></div></td><td class="tableRole" data-label="Role"><button type="button" class="tableRoleButton" data-role-details="'+clean(j.id)+'" aria-expanded="false">'+clean(j.title)+'</button><div class="tableRoleMeta"><span class="contractTag">'+clean(contractLabel(j))+'</span><span>'+clean(divisionLabel(j))+'</span><span class="pill tier'+roleTier(j)+'">Tier '+roleTier(j)+'</span></div><div class="tableRoleMeta tableSignals"><span>'+clean(status)+'</span>'+(j.eligibilityFlags?.length?'<span class="roleCaution">Check eligibility</span>':'')+(match?.score!=null?'<span>CV '+match.score+'/100</span>':'')+'</div></td><td class="locationCell" data-label="Location / start"><strong>'+clean(place)+'</strong><small>'+clean(start)+'</small></td><td class="deadlineCell" data-label="Deadline">'+(d?'<time datetime="'+clean(d)+'" class="'+(days>=0&&days<=7?'urgentDate':'')+'">'+clean(when(d))+'</time><small>'+clean(days<0?'Passed':days===0?'Today':days+'d left')+'</small>':'<span class="dateUnknown">Not confirmed</span>')+'</td><td class="actionCell" data-label="Actions"><div class="roleActionTop"><a class="tableApply" href="'+href(j.url)+'" target="_blank" rel="noopener">Apply ↗</a><button class="roleSave '+(x.saved?'isSaved':'')+'" type="button" data-save-role="'+clean(j.id)+'" aria-label="'+(x.saved?'Unsave':'Save')+' role" aria-pressed="'+!!x.saved+'">'+(x.saved?'★':'☆')+'</button></div><label class="tableApplied"><input type="checkbox" data-key="'+clean(kjob(j))+'" data-field="applied" '+(x.applied?'checked':'')+'> Applied</label></td></tr>';
 }).join('');
 return '<div class="roleTableScroll"><table class="roleTable"><colgroup><col class="colPublished"><col class="colCompany"><col class="colRole"><col class="colLocation"><col class="colDeadline"><col class="colAction"></colgroup><thead><tr><th>Published</th><th>Company / type</th><th>Role / division</th><th>Location / start</th><th>Deadline</th><th>Actions</th></tr></thead><tbody>'+body+'</tbody></table></div>';
}
function sortJobs(list){let sort=$('roleSort').value,fit=j=>window.CareerCV&&window.CareerCV.ready()?(window.CareerCV.score(j).score??-1):careerPriority(j).score;return list.sort((a,b)=>sort==='priority'?targetScore(b)-targetScore(a)||fit(b)-fit(a)||a.company.localeCompare(b.company):sort==='company'?a.company.localeCompare(b.company)||a.title.localeCompare(b.title):sort==='deadline'?(verifiedDeadline(a)||'9999').localeCompare(verifiedDeadline(b)||'9999'):sort==='published'?publishedDate(b).localeCompare(publishedDate(a))||detectedAt(b).localeCompare(detectedAt(a)):detectedAt(b).localeCompare(detectedAt(a))||a.company.localeCompare(b.company))}
function renderJobs(){let q=$('searchInput').value.trim().toLowerCase(),t=$('roleCategory').value,f=$('roleStatus').value,exp=$('experienceFilter').value,elig=$('eligibilityFilter').value,loc=$('locationFilter').value;
let found=sortJobs(jobs.filter(j=>{const r=roleSignals(j),deadline=verifiedDeadline(j),days=daysUntil(deadline),apply=entry(kjob(j)).applied;
if(isArchived(j)&&f!=='archive'&&f!=='applied')return false;
if(f==='archive'&&!isArchived(j))return false;
if((r.onlyNational||r.priorIntake)&&elig!=='national'&&!apply)return false;
return (!q||[j.company,j.title,j.location,j.programme,j.division].join(' ').toLowerCase().includes(q))
&&(!$('careerTrack').value||careerTrackFor(j)===$('careerTrack').value)
&&(!$('intakeFilter').value||intake(j)[0]===$('intakeFilter').value)
&&(!t||roleType(j)===t)
&&(!f||(f==='feed'&&['ashby','greenhouse','workday','smartrecruiters','oracle'].includes(j.source)&&j.status==='active')||(f==='manual'&&j.source==='curated')||(f==='applied'&&apply)||(f==='saved'&&entry(kjob(j)).saved)||(f==='week'&&addedThisWeek(j))||(f==='soon'&&days>=0&&days<=7)||(f==='archive'&&isArchived(j))||(f==='expired'&&days<0)||(f==='unknown'&&!deadline)||(f==='watch'&&!!j.deadlineChangedAt))
&&(!exp||(exp==='intern'&&r.intern)||(exp==='senior'&&r.senior)||(exp==='early'&&!r.senior&&!r.intern))
&&(!elig||(elig==='mba'&&r.mba)||(elig==='national'&&r.national)||(elig==='quant'&&r.quant)||(elig==='nominal'&&!r.mba&&!r.national&&!r.quant))
&&(!loc||(loc==='uae'&&r.uae)||(loc==='uncertain'&&!r.uae))
;
}));
$('openingsSummary').textContent=found.length+' job links shown · '+jobs.filter(j=>!isArchived(j)&&addedThisWeek(j)&&!roleSignals(j).onlyNational&&!roleSignals(j).priorIntake).length+' relevant links published this week · '+jobs.filter(isArchived).length+' archived · '+(coverage.verifiedFeeds||0)+' verified feeds. Monitoring incomplete.';
$('jobList').innerHTML=found.length?roleTable(found,'openings'):'<div class="empty">No matching job links. Try fewer filters or visit the firm directory.</div>'; }
function avatar(name){let bits=name.replace(/[^\p{L}\p{N} ]/gu,'').split(/\s+/).filter(Boolean);return clean((bits.length>1?bits.slice(0,2).map(b=>b[0]).join(''):name.slice(0,2)).toUpperCase())}
function filterCompanies(){let q=$('companySearch').value.trim().toLowerCase(),sector=$('companySector').value,filter=$('companyFilter').value;
return companies.map((c,i)=>({...c,_i:i})).filter(c=>{let list=jobs.filter(j=>j.company===c.name&&!isArchived(j));let x=entry(kcompany(c._i));return (!q||[c.name,c.category,c.geo,c.fit,firmClass(c)[0],'Tier '+firmClass(c)[1],...(c.aliases||[]),...(c.divisions||[]),...(c.tags||[]),...list.map(j=>j.title)].join(' ').toLowerCase().includes(q))&&(!sector||sector===c.category)&&(!filter||(filter==='withjobs'&&list.length)||(filter==='due'&&isDue(c,c._i))||(filter==='tier'+firmClass(c)[1])||(filter==='saved'&&x.saved)||(filter==='verified'&&c.presenceStatus==='Verified UAE vacancy example'))}).sort((a,b)=>(!!entry(kcompany(b._i)).saved)-(!!entry(kcompany(a._i)).saved)||firmClass(a)[1]-firmClass(b)[1]||a.name.localeCompare(b.name));}
function renderChips(){let sec=$('companySector').value;let count={};companies.forEach(c=>count[c.category]=(count[c.category]||0)+1);$('sectorChips').innerHTML=`<button class="${sec?'':'selected'}" data-sector="">All sectors · ${companies.length}</button>`+Object.keys(count).sort().map(x=>`<button data-sector="${clean(x)}" class="${sec===x?'selected':''}">${clean(x)} · ${count[x]}</button>`).join('')}
function renderCompanies(){let found=filterCompanies(),q=$('companySearch').value.trim().toLowerCase(),sector=$('companySector').value,filter=$('companyFilter').value;
 const n=showAll||q||sector||filter?found.length:Math.min(found.length,40);
 $('companySummary').textContent=found.length+' matching international employers · select a firm to open its application guide';
 $('companyList').innerHTML=found.length?found.slice(0,n).map(c=>{let list=jobs.filter(j=>j.company===c.name&&!isArchived(j)),x=entry(kcompany(c._i));return `<article class="firmtile"><div class="tileupper">${brandLogo(c.name)}<div style="min-width:0"><h3>${clean(c.name)}</h3><div class="pills"><span class="pill tier${firmClass(c)[1]}">Tier ${firmClass(c)[1]}</span><span class="pill">${clean(firmClass(c)[0])}</span><span class="pill">${clean(c.category)}</span>${list.length?`<span class="pill good">${list.length} job links</span>`:''}${monitoringBadge(c.name)}</div></div></div><p>${clean(c.fit||'Finance / investment roles')}</p><div class="tilecontrols"><button class="savedbtn ${x.saved?'on':''}" data-save-firm="${clean(c.id)}" title="Save as target employer">${x.saved?'★ Saved':'☆ Save'}</button><button class="btn" data-open-firm="${clean(c.id)}" aria-label="Open career guide for ${clean(c.name)}">View firm →</button></div></article>`}).join('')+(found.length>n?`<div style="padding:14px 0"><button id="showMore" class="btn">Show all ${found.length} firms ↓</button></div>`:''):'<div class="empty">No firms match these filters. Clear the search or choose a different sector.</div>';
 renderChips()
}
const GUIDES={
 'Asset management':{about:'Global investment managers allocate client capital across equities, fixed income, alternatives and multi-asset portfolios. Investment research, portfolio evaluation and risk analysis are central to many roles.',roles:['Investment Research Analyst','Equity Research Analyst','Fixed Income / Credit Analyst','Portfolio Analyst','Investment Risk Analyst','Institutional Investment Associate'],prep:'Be able to discuss an investment thesis, portfolio risk and performance, financial statements and asset-allocation decisions.'},
 'Hedge funds':{about:'International alternative managers use fundamental, macro, credit or systematic strategies. Research, portfolio risk and investment operations roles differ substantially in quantitative requirements.',roles:['Investment Analyst','Fundamental Equity Analyst','Credit Analyst','Portfolio Risk Analyst','Investment Strategy Associate','Investor Relations Analyst'],prep:'Prepare a stock or credit investment thesis, explain risk/reward and catalysts, and understand derivatives. Quantitative roles can require advanced mathematics, programming and statistics.'},
 'Investment banking':{about:'International advisory and investment banks work on M&A, capital raising, restructuring and transaction execution. Valuation modelling, financial accounting and transaction execution are important technical skills.',roles:['Investment Banking Analyst','M&A / Advisory Analyst','Debt Capital Markets Analyst','Leveraged Finance Analyst','Restructuring Analyst','Investment Banking Off-cycle Intern'],prep:'Practise three-statement modelling, DCF and comparables, enterprise versus equity value, recent transactions and deal rationale.'},
 'Global & corporate banking':{about:'International banking groups provide corporate coverage, lending, syndicated and structured financing, transaction banking, debt markets and risk management.',roles:['Corporate Banking Analyst','Structured Finance Analyst','Credit Analyst','Debt Capital Markets Analyst','Project Finance Analyst','Transaction Banking Analyst'],prep:'Focus on credit analysis, working-capital funding, debt capacity, cash conversion, covenants and structuring; use concrete financing transaction examples.'},
 'Private banking & wealth':{about:'International private banks and wealth-management platforms advise high-net-worth individuals and institutions on asset allocation, investment solutions and portfolio construction.',roles:['Investment Advisory Analyst','Portfolio Advisory Associate','Wealth Investment Analyst','Product Specialist','Investment Solutions Analyst','Assistant Relationship Manager — Investments'],prep:'Review multi-asset portfolios, bond and equity allocation, client suitability, portfolio performance and investment-product differences.'},
 'Private equity & credit':{about:'Global alternatives managers invest through buyouts, infrastructure, real assets, direct lending, distressed credit and private-market portfolios.',roles:['Private Credit Analyst','Investment Analyst','Portfolio Monitoring Analyst','Infrastructure Investment Analyst','Investment Risk Analyst','Investor Relations Associate'],prep:'Know enterprise valuation, credit and covenant analysis, capital structure, IRR/MOIC, downside scenarios and investment committee reasoning.'},
 'Consulting & deals':{about:'Established international consultancies work on corporate strategy, restructuring, business transformation, transaction due diligence and value creation. Financial analysis and transaction experience are especially relevant to financial-services and deals teams.',roles:['Strategy Consultant','Financial Services Consultant','Transaction Advisory Analyst','Commercial Due Diligence Analyst','Restructuring Analyst','Valuations Associate'],prep:'Practise case interviews with MECE frameworks, market sizing, profitability and market entry. For Deals, add financial modelling, accounting and valuation.'},
 'Ratings, research & data':{about:'International rating agencies, investment data firms and analytics providers support capital markets through credit opinions, quantitative research, financial information and risk tools.',roles:['Credit Ratings Analyst','Investment Research Analyst','Financial Research Analyst','Market Data Analyst','Portfolio Analytics Associate','Risk Analyst'],prep:'Be comfortable interpreting financial statements, cash flows and debt metrics; discuss industry risks, financial markets and clear research conclusions.'}
};
function guideFor(c){return GUIDES[c.category]||GUIDES['Asset management']}
function profileBody(c){let i=companies.findIndex(x=>x.id===c.id),key=kcompany(i),x=entry(key),g=guideFor(c),list=jobs.filter(j=>j.company===c.name&&!isArchived(j)),isCareers=/careers|career|jobs|recrutement|graduate|job-search|job-boards/i.test(c.url);
 let stages=['Find an eligible role','Tailor CV and application','Employer screening / assessments','Interview preparation and follow-up'];
 let desc=['Verify the Dubai/UAE location, experience level, degree, internship eligibility and any published deadline.','Connect your private-credit, transactions, financial-statement and analytical experience to the specific position.','Recruitment steps depend on the firm and role. Track screening calls, numerical tests, case studies, technical tests and interview dates.','Prepare 2–3 relevant examples, a market or transaction discussion, and technical topics for your target role. Save your next action.'];
 return `<div class="profilehero"><div class="eyebrow">INTERNATIONAL FIRM PROFILE <span class="hseparator"></span> ${clean(c.category).toUpperCase()}</div><h2>${clean(c.name)}</h2><p>${clean(g.about)}</p><div class="profiletags"><span class="pill">${clean(c.priority)} tracking priority</span><span class="pill">${clean(c.tier||'International firm')}</span><span class="pill">${clean(c.presenceStatus||'UAE presence not independently checked')}</span>${monitoringBadge(c.name)}</div>${c.divisions?.length?`<div class="eligibilitynote">Divisions covered by this official portal: ${clean(c.divisions.join(' · '))}</div>`:''}<div class="profilecta"><a class="btn primary" target="_blank" rel="noopener" href="${href(c.url)}">${isCareers?'Official careers / applications ↗':'Official website ↗'}</a><a class="btn" href="#openings" data-close-profile="1">Browse direct job links</a></div></div>
 <div class="profilebody"><div class="profileleft"><section class="profileblock"><h3>Career development pathways</h3><p>Relevant skills and requirements depend on the specific role and employer.</p><div class="targetlist">${g.roles.map(r=>`<span>${clean(r)}</span>`).join('')}</div></section>
 <section class="profileblock"><h3>How to apply · step by step</h3><p class="tiny">Practical general process, not a verified company-specific hiring timeline.</p>${stages.map((v,i)=>`<div class="processitem"><div class="processnum">${i+1}</div><div><b>${clean(v)}</b><p>${clean(desc[i])}</p></div></div>`).join('')}</section>
 <section class="profileblock"><h3>What to prepare</h3><p>${clean(g.prep)}</p></section>
 <section class="profileblock"><div class="sectionline"><h3>Job postings linked to this firm</h3><span class="pill">${list.length} direct / feed links</span></div>${list.length?list.map(j=>`<div class="profilejob"><b>${clean(j.title)}</b><p>${clean(j.location)} · ${clean(j.programme)} ${j.deadline?'· Deadline '+clean(when(j.deadline)):''}</p><a target="_blank" rel="noopener" href="${href(j.url)}">View official job posting ↗</a> <span class="tiny">${feedFresh(j)?'Verified in latest feed':'Verify posting status'}</span></div>`).join(''):'<div class="empty">No specific Dubai vacancy is linked yet. Check the official applications page. The separate daily ChatGPT alert may flag future roles.</div>'}</section>
 </div><div class="profileright"><div class="profilebox"><h3>Your application checklist</h3><div class="companyrow"><label class="checklabel"><input type="checkbox" data-key="${clean(key)}" data-field="saved" ${x.saved?'checked':''}> ★ Save firm</label><label class="checklabel"><input type="checkbox" data-key="${clean(key)}" data-field="reviewed" ${x.reviewed?'checked':''}> Reviewed</label><label class="checklabel"><input type="checkbox" data-key="${clean(key)}" data-field="applied" ${x.applied?'checked':''}> Applied</label></div><div class="track"><label class="fieldlabel">Next check<input type="date" data-key="${clean(key)}" data-field="check" value="${clean(x.check||reviewDate(i))}"></label><label class="fieldlabel">Application role / link<input type="text" data-key="${clean(key)}" data-field="url" value="${clean(x.url||'')}" placeholder="Paste a role URL"></label></div><label class="fieldlabel">My notes<textarea data-key="${clean(key)}" data-field="notes" placeholder="Who contacted me? What is the interview process? Next steps…">${clean(x.notes||'')}</textarea></label><p class="profilenote">Saved privately in this browser. Open Notes to download a backup.</p></div><div class="profilebox"><h3>Good target titles</h3><p>${clean(c.fit)}</p><div class="separator"></div><p class="tiny">Check the employer's career portal for actual vacancies and eligibility. Directory inclusion does not mean it is hiring in Dubai now.</p></div></div></div>`;
}
let activeFirm=null;
function openFirm(id){let c=companies.find(x=>x.id===id);if(!c)return;activeFirm=c.id;$('firmModalBody').innerHTML=profileBody(c);$('firmModal').hidden=false;document.body.style.overflow='hidden';history.replaceState(null,'','#firm/'+encodeURIComponent(c.id));$('firmModal').querySelector('.modalpage').scrollTop=0}
function closeFirm(){if($('firmModal').hidden)return;$('firmModal').hidden=true;document.body.style.overflow='';activeFirm=null;setPanel('companies')}
function searchFirms(q){q=(q||'').trim().toLowerCase();if(!q)return[];return companies.map(c=>({...c,score:(c.name.toLowerCase()===q?100:c.name.toLowerCase().startsWith(q)?70:c.name.toLowerCase().includes(q)?50:0)+(c.fit||'').toLowerCase().includes(q)*10+(c.category||'').toLowerCase().includes(q)*5+[...(c.tags||[]) ,...(c.aliases||[]),...(c.divisions||[])].some(t=>t.toLowerCase().includes(q))*20+(c.priority==='High'?1:0)})).filter(c=>c.score>0).sort((a,b)=>b.score-a.score||a.name.localeCompare(b.name))}
function suggest(q){let found=searchFirms(q).slice(0,9);$('globalResults').hidden=!q.trim();$('globalResults').innerHTML=found.length?found.map((c,i)=>`<button role="option" class="suggestion" data-suggest="${clean(c.id)}"><span><span class="suggname">${clean(c.name)}</span><br><span class="suggmeta">${clean(c.category)} · ${clean(c.fit)}</span></span><span class="keyhint">Open ↗</span></button>`).join(''):'<div class="empty">No match. Try a sector such as asset management, credit or consulting.</div>'}
let applicationFilter='all',applicationQuery='',applicationExpanded=new Set();
function renderApplications(){
 const all=jobs.filter(j=>entry(kjob(j)).applied).sort((a,b)=>(entry(kjob(b)).date||'').localeCompare(entry(kjob(a)).date||''));
 const stage=j=>entry(kjob(j)).stage||'Applied', closed=j=>['Rejected','Closed','Withdrawn','Offer declined','Offer accepted'].includes(stage(j)), interview=j=>/assessment|hirevue|prvi|interview|round [123]|case|modelling|superday/i.test(stage(j));
 for(const j of all){const x=entry(kjob(j));x.jobSnapshot={id:j.id,company:j.company,title:j.title,url:j.url,location:j.location,programme:j.programme,source:j.source,status:j.status,deadline:j.deadline||'',publishedAt:j.publishedAt||'',eligibilityFlags:[]};}
 persist();
 $('applicationCounts').innerHTML=[['all','All',all.length],['active','In progress',all.filter(j=>!closed(j)&&stage(j)!=='Offer').length],['interview','Interviews / tests',all.filter(interview).length],['offer','Offers',all.filter(j=>stage(j)==='Offer').length],['closed','Closed',all.filter(closed).length]].map(([k,label,n])=>`<button type="button" class="appFilter ${applicationFilter===k?'selected':''}" data-app-filter="${k}">${label} <b>${n}</b></button>`).join('');
 const list=all.filter(j=>(applicationFilter==='all'||applicationFilter==='active'&&!closed(j)&&stage(j)!=='Offer'||applicationFilter==='interview'&&interview(j)||applicationFilter==='offer'&&stage(j)==='Offer'||applicationFilter==='closed'&&closed(j))&&[j.company,j.title,stage(j)].join(' ').toLowerCase().includes(applicationQuery));
 $('applicationList').innerHTML=list.length?list.map(j=>{const x=entry(kjob(j)),k=clean(kjob(j)),st=stage(j),next=x.interviewDate||x.followdate||'',open=applicationExpanded.has(j.id);return `<article class="appRow"><button type="button" class="appRowMain" data-app-expand="${clean(j.id)}" aria-expanded="${open}"><span class="appIdentity">${brandLogo(j.company)}<span><strong>${clean(j.title)}</strong><small>${clean(j.company)} · ${clean(j.location||'')}</small></span></span><span class="appDate"><small>Applied</small>${clean(when(x.date)||'—')}</span><span class="appStage" data-stage="${clean(st)}">${clean(st)}</span><span class="appDate"><small>Next date</small>${clean(when(next)||'—')}</span><span class="appExpand">${open?'−':'+'} <small>Notes</small></span></button>${open?`<div class="appDetails">${jobTrack(j)}<label class="fieldlabel">Interview / assessment date<input type="date" data-key="${k}" data-field="interviewDate" value="${clean(x.interviewDate||'')}"></label><div class="appDetailFooter"><a href="${href(j.url)}" target="_blank" rel="noopener">Official listing ↗</a><label><input type="checkbox" data-key="${k}" data-field="applied" checked> Applied</label><small>Saved locally</small></div></div>`:''}</article>`;}).join(''):'<div class="empty">No applications match this view.</div>';
}
document.addEventListener('click',e=>{const f=e.target.closest('[data-app-filter]');if(f){applicationFilter=f.dataset.appFilter;renderApplications();return}const b=e.target.closest('[data-app-expand]');if(b){const id=b.dataset.appExpand;if(applicationExpanded.has(id))applicationExpanded.delete(id);else applicationExpanded.add(id);renderApplications();}});
$('applicationSearch').addEventListener('input',e=>{applicationQuery=e.target.value.trim().toLowerCase();renderApplications()});
function renderDashboard(){
 let now=today(),active=jobs.filter(j=>!isArchived(j)&&!roleSignals(j).onlyNational&&!roleSignals(j).priorIntake),newJobs=active.filter(addedThisWeek).sort((a,b)=>(b.firstSeenAt||b.publishedAt||'').localeCompare(a.firstSeenAt||a.publishedAt||''));
 const soon=active.filter(j=>{const d=daysUntil(verifiedDeadline(j));return d>=0&&d<=7&&!entry(kjob(j)).applied}).sort((a,b)=>verifiedDeadline(a).localeCompare(verifiedDeadline(b)));
 const applied=jobs.filter(j=>entry(kjob(j)).applied).sort((a,b)=>(entry(kjob(b)).date||'').localeCompare(entry(kjob(a)).date||''));
 const savedFirms=companies.filter((c,i)=>entry(kcompany(i)).saved);
 const renderRole=(j,details)=>`<div class="dashitem"><div class="dashEmployer">${brandLogo(j.company)}<div><strong>${clean(j.title)}</strong><small>${clean(j.company)}${details?' · '+clean(details):''}</small></div></div><a href="${href(j.url)}" target="_blank" rel="noopener">Open ↗</a></div>`;
 const queue=active.filter(j=>!entry(kjob(j)).applied&&targetScore(j)>=55&&intake(j)[0]!=='later'&&intake(j)[0]!=='summer').sort((a,b)=>targetScore(b)-targetScore(a)).slice(0,6);
 const summer=active.filter(j=>!entry(kjob(j)).applied&&intake(j)[0]==='summer').sort((a,b)=>targetScore(b)-targetScore(a)).slice(0,8);
 $('summerQueue').innerHTML=summer.length?summer.map(j=>renderRole(j,intake(j)[1])).join(''):'<div class="dashmute">No unsubmitted summer links identified in the current feed. Check employer portals.</div>';
 $('targetQueue').innerHTML=queue.length?queue.map(j=>renderRole(j,intake(j)[1])).join(''):'<div class="dashmute">No high-fit unsubmitted links in the current feed. Check the firm directory.</div>';
 $('newJobs').innerHTML=roleTable(active.filter(j=>publishedDate(j)).sort((a,b)=>publishedDate(b).localeCompare(publishedDate(a))||detectedAt(b).localeCompare(detectedAt(a))).slice(0,12),'recent');
 $('closingJobs').innerHTML=soon.length?soon.slice(0,4).map(j=>renderRole(j,when(verifiedDeadline(j)))).join(''):'<div class="dashmute">No verified deadlines within 7 days. Most employer feeds do not supply closing dates.</div>';
 $('myApplications').innerHTML=applied.length?applied.slice(0,4).map(j=>renderRole(j,entry(kjob(j)).stage||'Applied')).join(''):'<div class="dashmute">Nothing marked Applied yet. Open a role and tick Applied when you submit.</div>';
 $('priorityFirms').innerHTML=savedFirms.length?savedFirms.slice(0,5).map(c=>`<div class="dashitem"><div><strong>${clean(c.name)}</strong><small>${clean(c.category)}</small></div><button class="savedbtn on" data-dashboard-firm="${clean(c.id)}">Open →</button></div>`).join(''):'<div class="dashmute">Save companies in Explore firms to create your priority shortlist.</div>';
 const expired=jobs.filter(isArchived).length;
 $('dashboardFooter').innerHTML=`<b>${expired} archived or withdrawn link${expired===1?'':'s'}</b> · ${jobs.filter(j=>!verifiedDeadline(j)).length} links have no published employer deadline · ${meta.sources?.filter(x=>x.status==='ok').length||0} complete and ${meta.sources?.filter(x=>x.status==='partial').length||0} partial scans of ${meta.sources?.length||5} configured feeds. <a href="#companies">Browse monitoring status</a>`;
}
function updateStats(){ $('companyCount').textContent=companies.length;$('heroFirmCount').textContent=companies.length;$('roleCount').textContent=jobs.filter(j=>!roleSignals(j).onlyNational&&!roleSignals(j).priorIntake).length;let appliedJobs=jobs.filter(j=>entry(kjob(j)).applied).length;let appliedFirms=new Set(jobs.filter(j=>entry(kjob(j)).applied).map(j=>j.company));companies.forEach((c,i)=>{if(entry(kcompany(i)).applied)appliedFirms.add(c.name)});$('appliedCount').textContent=appliedFirms.size;let due=companies.map((c,i)=>({c,i})).filter(z=>isDue(z.c,z.i));$('dueCount').textContent=due.length;$('todayList').innerHTML=due.length?due.slice(0,6).map(z=>`<p style="margin:11px 0"><b>${clean(z.c.name)}</b><br><span class="small">Review ${clean(when(entry(kcompany(z.i)).check||reviewDate(z.i)))}</span><br><a target="_blank" rel="noopener" href="${href(z.c.url)}">Open jobs ↗</a></p>`).join(''):'<p>No employer reviews due today.</p>';renderDashboard();renderApplications();}
function renderHealth(){const ok=meta.lastSuccessfulAt;const parseDate=d=>{if(!d)return '';try{return new Date(d).toLocaleString('en-GB',{timeZone:'Asia/Dubai',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})+' Dubai'}catch(e){return d}};const sources=meta.sources||[],complete=sources.filter(x=>x.status==='ok').length,partial=sources.filter(x=>x.status==='partial').length;$('lastChecked').textContent=ok?'Last successful feed check: '+parseDate(ok):'Scheduled feed check not yet confirmed';$('liveText').textContent=ok?'Supported feeds checked; coverage varies':'Preview · deployment required';$('liveDot').className='dot '+(ok?'ok':'warn');$('feedCount').textContent=complete+' complete · '+partial+' partial · '+sources.filter(x=>x.status==='failed').length+' failed / '+(sources.length||5)+' feeds';$('healthList').innerHTML=sources.length?sources.map(s=>`<p><span class="dot ${s.status==='ok'?'ok':'warn'}"></span> <b>${clean(s.company+(s.board?' · '+s.board:''))}</b><br><span class="tiny">${s.status==='ok'?s.count+' UAE-matching roles · full board scan':s.status==='partial'?s.count+' UAE-matching roles · keyword scan only; may miss jobs':s.status==='failed'?'Feed unavailable; last known roles retained'+(s.error?' · '+clean(s.error):''):clean(s.status)}</span></p>`).join(''):'<p>The live updater has not run yet. Follow the setup guide to activate automatic checks.</p>'}
function renderSetup(){let done=(saved.setup||[]).filter(Boolean).length;$('setupProgress').style.width=(done/6*100)+'%';$('setupProgressText').textContent=done+' / 6 complete';document.querySelectorAll('[data-setup]').forEach(x=>x.checked=!!saved.setup[+x.dataset.setup])}
function updateForm(ev){let t=ev.target,k=t.dataset.key,field=t.dataset.field;if(!k||!field)return;let x=entry(k);x[field]=t.type==='checkbox'?t.checked:t.value;if(field==='applied'&&t.checked){if(!x.date)x.date=today();if(!x.stage||x.stage==='To review')x.stage='Applied'}persist();updateStats();if(['applied','deadline','check','saved'].includes(field)){renderJobs();renderCompanies();if(activeFirm&&$('firmModal')&&!$('firmModal').hidden){let c=companies.find(z=>z.id===activeFirm);if(c)$('firmModalBody').innerHTML=profileBody(c)}}}
function download(name,contents,mime){let u=URL.createObjectURL(new Blob([contents],{type:mime}));let a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function exportBackup(){download('career-watch-private-backup.json',JSON.stringify({format:'career-watch-v1',savedAt:new Date().toISOString(),state:saved},null,2),'application/json')}
function exportCsv(){const rows=[['Company','Role','URL','Source','Published deadline','Personal deadline','Applied','Applied date','Stage','Follow up','Reference','Recruiter','Notes']];jobs.forEach(j=>{let s=entry(kjob(j));rows.push([j.company,j.title,j.url,j.source,j.deadline||'',s.deadline||'',s.applied?'Yes':'No',s.date||'',s.stage||'',s.followdate||'',s.ref||'',s.recruiter||'',s.notes||''])});download('career-watch-applications.csv',rows.map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\r\n'),'text/csv;charset=utf-8')}
function parseBackup(x){if(x.format==='career-watch-v1'&&x.state)return x.state;
 // Import backups from the prior version: c0..c104 and r0..r7.
 if(x&&typeof x==='object'&&Object.keys(x).some(k=>/^c\d+$|^r\d+$/.test(k))){let old={entries:{},notes:'',setup:saved.setup||[]};Object.entries(x).forEach(([key,val])=>{if(/^c\d+$/.test(key))old.entries[key]=val;else if(/^r\d+$/.test(key)){let ix=Number(key.slice(1));let found=jobs.find(j=>j.legacyIndex===ix);if(found)old.entries[kjob(found)]=val}else if(key==='generalnotes')old.notes=typeof val==='string'?val:val?.text||''});return old}
 return null}
async function loadLive(){if(location.protocol==='file:'){renderHealth();return}try{let r=await fetch('data/jobs.json?v='+Date.now(),{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);let d=await r.json();if(!Array.isArray(d.jobs))throw Error('Invalid jobs file');const keep=new Map(d.jobs.map(j=>[j.id,j]));for(const j of [...STATIC_JOBS,...jobs])if(!keep.has(j.id)&&(j.id==='accor-ref5862w'||entry(kjob(j)).applied))keep.set(j.id,j);for(const [k,x] of Object.entries(saved.entries))if(k.startsWith('job:')&&x.applied&&x.jobSnapshot&&!keep.has(k.slice(4)))keep.set(k.slice(4),x.jobSnapshot);jobs=[...keep.values()];meta=d.meta||{};renderHealth();renderJobs();renderCompanies();updateStats()}catch(e){renderHealth();$('lastChecked').textContent='Using bundled data · live feed unavailable: '+String(e.message)}}
// Preserve accessible notes saved under old key if this is first run in the same origin.
try{let legacy=localStorage.getItem('career_watch_v3');if(legacy&&!localStorage.getItem(STORE)){let old=parseBackup(JSON.parse(legacy));if(old){saved={...saved,...old};persist()}}}catch(e){}
$('notesInput').value=saved.notes||'';$('notesInput').addEventListener('input',e=>{saved.notes=e.target.value;persist();$('notesSaved').textContent='Saved in this browser'});
function setPanel(name,updateHash=true){
 const allowed=['openings','dashboard','companies','notes','applications'];
 if(!allowed.includes(name))name='openings';
 document.body.dataset.panel=name;
 $('atlasTitle').textContent=({dashboard:'Dashboard',openings:'Opportunities',companies:'Employer directory',notes:'Application notes',applications:'My Applications'})[name];
 document.querySelectorAll('.nav a[data-panel]').forEach(a=>{
  const selected=a.dataset.panel===name;
  a.classList.toggle('active',selected);
  if(selected)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
 });
 if(updateHash)history.replaceState(null,'','#'+name);
 window.scrollTo(0,0);
}
document.addEventListener('click',e=>{
 const a=e.target.closest('a[href^="#"]');
 if(!a)return;
 const h=a.getAttribute('href');
 if(h==='#cvPrivate'){
  e.preventDefault();setPanel('openings');$('cvPrivate').querySelector('details').open=true;return;
 }
 const name=h.slice(1);
 if(['openings','dashboard','companies','notes','applications'].includes(name)){
  e.preventDefault();setPanel(name);
 }
});
window.addEventListener('hashchange',()=>{
 const name=location.hash.slice(1);
 if(['openings','dashboard','companies','notes','applications'].includes(name))setPanel(name,false);
});
setPanel(['openings','dashboard','companies','notes','applications'].includes(location.hash.slice(1))?location.hash.slice(1):'openings',false);
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-intake-shortcut],[data-track-shortcut]');if(!b)return;
 $('searchInput').value='';$('roleStatus').value='';$('roleCategory').value='';$('experienceFilter').value='';$('eligibilityFilter').value='';$('locationFilter').value='';$('roleSort').value='priority';
 $('intakeFilter').value=b.hasAttribute('data-intake-shortcut')?b.dataset.intakeShortcut:'';
 $('careerTrack').value=b.hasAttribute('data-track-shortcut')?b.dataset.trackShortcut:'';
 setPanel('openings');renderJobs();
});
$('navSearch').addEventListener('click',()=>{setPanel('companies');$('companySearch').focus()});
$('searchButton').addEventListener('click',()=>renderJobs());$('clearButton').addEventListener('click',()=>{['searchInput','roleCategory','roleStatus','experienceFilter','eligibilityFilter','locationFilter','intakeFilter','careerTrack'].forEach(id=>$(id).value='');renderJobs()});
['searchInput','roleCategory','roleStatus','roleSort','experienceFilter','eligibilityFilter','locationFilter','intakeFilter','careerTrack'].forEach(x=>$(x).addEventListener('input',renderJobs));
$('companySearchButton').addEventListener('click',renderCompanies);['companySearch','companySector','companyFilter'].forEach(x=>$(x).addEventListener('input',renderCompanies));
$('companyList').addEventListener('click',e=>{let saveBtn=e.target.closest('[data-save-firm]');if(saveBtn){let i=companies.findIndex(c=>c.id===saveBtn.dataset.saveFirm);if(i>=0){let x=entry(kcompany(i));x.saved=!x.saved;persist();renderCompanies();updateStats()}return;}if(e.target.id==='showMore'){showAll=true;renderCompanies()}let el=e.target.closest('[data-open-firm]');if(el)openFirm(el.dataset.openFirm)});
$('sectorChips').addEventListener('click',e=>{let el=e.target.closest('[data-sector]');if(el){$('companySector').value=el.dataset.sector;renderCompanies()}});
$('globalSearch').addEventListener('input',e=>suggest(e.target.value));
$('globalSearch').addEventListener('keydown',e=>{if(e.key==='Enter'){let f=searchFirms(e.target.value)[0];if(f){openFirm(f.id);$('globalResults').hidden=true}}else if(e.key==='Escape')$('globalResults').hidden=true});
$('globalSearchButton').addEventListener('click',()=>{let found=searchFirms($('globalSearch').value);if(found.length){openFirm(found[0].id);$('globalResults').hidden=true}else if($('globalSearch').value.trim()){$('companySearch').value=$('globalSearch').value;renderCompanies();setPanel('companies')}else{$('globalSearch').focus()}});
$('globalResults').addEventListener('click',e=>{let btn=e.target.closest('[data-suggest]');if(btn){openFirm(btn.dataset.suggest);$('globalResults').hidden=true}});
document.addEventListener('click',e=>{if(!e.target.closest('.finder'))$('globalResults').hidden=true});
$('closeFirm').addEventListener('click',closeFirm);$('backToFirms').addEventListener('click',closeFirm);
$('firmModal').addEventListener('click',e=>{if(e.target.closest('[data-close-profile]')){closeFirm();setPanel('openings')}else if(e.target.closest('[data-close-firm]'))closeFirm()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('firmModal').hidden)closeFirm()});
$('firmModal').addEventListener('change',updateForm);
$('firmModal').addEventListener('input',e=>{let t=e.target;if(t.tagName==='TEXTAREA'||t.type==='text'){let k=t.dataset.key,f=t.dataset.field;if(k&&f){entry(k)[f]=t.value;persist()}}});

for(let id of ['jobList','companyList','newJobs','applicationList']){let el=$(id);el.addEventListener('change',updateForm);el.addEventListener('input',e=>{let t=e.target;if(t.tagName==='TEXTAREA'||t.type==='text'){let k=t.dataset.key,f=t.dataset.field;if(k&&f){entry(k)[f]=t.value;persist()}}})}

document.addEventListener('error',e=>{if(e.target?.matches?.('.employerLogo img'))e.target.hidden=true},true);
document.addEventListener('click',e=>{
 const save=e.target.closest('[data-save-role]');if(save){const j=jobs.find(z=>z.id===save.dataset.saveRole);if(!j)return;const x=entry(kjob(j));x.saved=!x.saved;persist();renderJobs();updateStats();return}
 const b=e.target.closest('[data-role-details]');if(b){const row=b.closest('tr'),j=jobs.find(z=>z.id===b.dataset.roleDetails);if(!j||!row)return;
 if(row.nextElementSibling?.classList.contains('roleExpanded')){row.nextElementSibling.remove();b.setAttribute('aria-expanded','false');return}
 const detail=document.createElement('tr');detail.className='roleExpanded';const cell=document.createElement('td');cell.colSpan=6;cell.innerHTML=jobCard(j).replaceAll('priority-note-'+clean(j.id),'priority-expanded-'+(b.closest('#newJobs')?'recent-':'all-')+clean(j.id));cell.querySelector('details')?.setAttribute('open','');detail.append(cell);row.after(detail);b.setAttribute('aria-expanded','true');return}
 const recent=e.target.closest('[data-recent-shortcut]');if(recent){for(const k of ['searchInput','roleCategory','roleStatus','experienceFilter','eligibilityFilter','locationFilter','intakeFilter','careerTrack'])$(k).value='';$('roleSort').value='published';setPanel('openings');renderJobs()}
});
if(window.CareerCV)window.CareerCV.onChange(()=>{renderJobs();updateStats()});
$('copyChecklist').addEventListener('click',()=>{const s='Application checklist\n1. Confirm location, eligibility, experience and deadline\n2. Tailor CV to role\n3. Apply on official employer portal\n4. Save requisition ID and apply date\n5. Record assessment/interview dates and follow-up';if(navigator.clipboard)navigator.clipboard.writeText(s).catch(()=>{});else alert(s)});
$('exportBackup').addEventListener('click',exportBackup);$('exportCsv').addEventListener('click',exportCsv);$('importBackup').addEventListener('click',()=>$('importFile').click());$('importFile').addEventListener('change',async e=>{let file=e.target.files[0];if(!file)return;try{let newState=parseBackup(JSON.parse(await file.text()));if(!newState||!newState.entries)throw Error('Unrecognized backup file');if(!confirm('Import this backup? It will replace your current local application notes and checkboxes.'))return;saved={entries:newState.entries||{},notes:newState.notes||'',setup:newState.setup||[]};persist();$('notesInput').value=saved.notes;renderJobs();renderCompanies();renderSetup();updateStats();alert('Backup imported.')}catch(err){alert('Could not import backup: '+err.message)}e.target.value=''});
$('setupSteps').addEventListener('change',e=>{if(e.target.dataset.setup!==undefined){saved.setup=saved.setup||[];saved.setup[+e.target.dataset.setup]=e.target.checked;persist();renderSetup()}});
$('refreshJobs').addEventListener('click',()=>loadLive());$('dashboard').addEventListener('click',e=>{let b=e.target.closest('[data-dashboard-firm]');if(b)openFirm(b.dataset.dashboardFirm)});$('scrollTop').addEventListener('click',()=>scrollTo({top:0,behavior:'smooth'}));
$('companySector').innerHTML+=[...new Set(companies.map(c=>c.category))].sort().map(c=>`<option>${clean(c)}</option>`).join('');
// Keep old company-level notes when profiles are consolidated. IDs of parent firms stay stable.
companies.forEach(c=>{for(const oldId of c.legacyIds||[]){let old=saved.entries['firm:'+oldId];if(old){let key='firm:'+c.id,merged=entry(key);if(old.notes&&!merged.notes)merged.notes=old.notes;if(old.saved)merged.saved=true;if(old.applied)merged.applied=true;delete saved.entries['firm:'+oldId]}}});
persist();renderSetup();renderHealth();renderJobs();renderCompanies();updateStats();loadLive();setInterval(loadLive,30*60*1000);if(location.hash.startsWith('#firm/')){let id=decodeURIComponent(location.hash.slice(6));openFirm(id)}
})();

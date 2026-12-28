
'use strict';
const $=id=>document.getElementById(id), root=$('root'),drawer=$('drawer');
const clean=v=>String(v??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const plain=v=>String(v||'').replace(/&#xa0;/gi,' ').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/<[^>]*>/g,' ').replace(/&amp;/g,'&').replace(/&#39;|&apos;/g,"'").replace(/&nbsp;/g,' ').replace(/&quot;/g,'"').replace(/\s+/g,' ').trim();
const safe=v=>/^https:\/\/[a-z\d.-]+(?:\/|$)/i.test(v||'')&&!/linkedin\.com|indeed\.com|efinancialcareers|wealthyhealthy/i.test(v)?clean(v):'';
const gulfDay=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Dubai'});
const date=v=>/T\d\d:\d\d/.test(v)&&Number.isFinite(Date.parse(v))?gulfDay.format(new Date(v)):String(v||'').slice(0,10);
const today=()=>gulfDay.format(new Date());
const diff=d=>d&&Number.isFinite(Date.parse(d))?Math.round((Date.parse(date(d))-Date.parse(today()))/86400000):Infinity;
const when=(d,year=false)=>d&&Number.isFinite(Date.parse(d))?new Date(d.length===7?d+'-01T12:00:00Z':date(d)+'T12:00:00Z').toLocaleDateString('en-GB',{day:d.length===7?undefined:'numeric',month:'short',year:year||d.length===7?'numeric':undefined,timeZone:'UTC'}):'—';
const elapsed=d=>!d?'—':diff(d)===0?'Today':diff(d)===-1?'Yesterday':diff(d)<0&&diff(d)>-30?-diff(d)+'d ago':when(d,true);
const left=d=>diff(d)===0?'Today':diff(d)===1?'Tomorrow':diff(d)<0?`${-diff(d)}d overdue`:`${diff(d)}d left`;
const uid=()=>crypto.randomUUID?.()||`${Date.now()}-${Math.random().toString(36).slice(2)}`;
const icons={plus:'M12 5v14M5 12h14',bookmark:'M6 4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v17l-6-4-6 4z',search:'M17 17l4 4 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0',sliders:'M4 6h5m4 0h7M4 12h10m4 0h2M4 18h2m4 0h10M9 4v4m7 2v4m-8 2v4',right:'M5 12h14m-6-6 6 6-6 6',arrow:'M6 18 18 6M6 6h12v12',close:'M6 6l12 12M18 6 6 18',calendar:'M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2ZM7 3v4m10-4v4M3 10h18m-13 4h1m3 0h1m3 0h1m-9 3h1m3 0h1',brief:'M4 7h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2Zm4 0V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M2 12q10 4 20 0M12 12v4',clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',layers:'m2 8 10-5 10 5-10 5Zm1 4 9 5 9-5M3 16l9 5 9-5',people:'M14 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M2 20v-2a4 4 0 0 1 4-4h8a4 4 0 0 1 4 4v2M17 4q6 4 0 8M20 15q2 1 2 5',tick:'m5 12 4 4L19 6',pulse:'M2 12h5l3-8 4 16 3-8h5',down:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',check:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0m-13 0 3 3 5-6'};
const icon=(k,n=18)=>`<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[k]}"/></svg>`;
const btn=(act,label,id='',cls='',title='')=>`<button type="button" data-act="${act}" data-id="${clean(id)}" class="${cls}" ${title?`title="${clean(title)}" aria-label="${clean(title)}"`:''}>${label}</button>`;
const link=(url,label='Official posting',cls='btn')=>safe(url)?`<a class="${cls}" href="${safe(url)}" target="_blank" rel="noopener noreferrer">${clean(label)} ${icon('arrow',13)}</a>`:'';
const opts=(items,val)=>items.map(i=>{let [v,l]=Array.isArray(i)?i:[i,i];return `<option value="${clean(v)}" ${v===val?'selected':''}>${clean(l)}</option>`}).join('');
const tag=(v,cls='')=>`<span class="pill ${cls}">${clean(v)}</span>`;
const dl=(a,b)=>`<div class="dl"><span>${clean(a)}</span><span>${clean(b)}</span></div>`;
const empty=(t,m='',action='')=>`<div class="empty"><b>${clean(t)}</b>${clean(m)}${action}</div>`;
const heading=(t,sub='',a='')=>`<div class="titleRow"><div><h1>${clean(t)}</h1>${sub?`<p>${clean(sub)}</p>`:''}</div><div class="actions">${a}</div></div>`;
const section=(t,a='')=>`<div class="sectionTop"><h2>${clean(t)}</h2>${a}</div>`;
const search=(label,v='',id='find')=>`<div class="search">${icon('search')}<input type="search" id="${id}" aria-label="${clean(label)}" placeholder="${clean(label)}" value="${clean(v)}" autocomplete="off"></div>`;
const fld=(n,l,v='',type='text',wide=false,extra='')=>`<label class="${wide?'wide':''}">${clean(l)}${Array.isArray(type)?`<select name="${n}" ${extra}>${opts(type,v)}</select>`:type==='area'?`<textarea name="${n}" ${extra}>${clean(v)}</textarea>`:`<input type="${type}" name="${n}" value="${clean(v)}" ${extra}>`}</label>`;
const dataKey='career_watch_live_v1',cvKey='career_atlas_private_cv_v1',eventsKey='career_atlas_events_v1';
let storageOK=true,saveTimer;
function read(k,f={}){try{return JSON.parse(localStorage.getItem(k)||'null')||f}catch{storageOK=false;return f}}
const saved=read(dataKey);
saved.entries ||= {};saved.profile ||= {};saved.contacts ||= [];saved.prep ||= {};saved.custom ||= {};
const state=k=>saved.entries[k]||{}, edit=k=>saved.entries[k]||=(Object.create(null)), key=j=>'job:'+j.id, app=j=>state(key(j));
function persist(){try{if(!storageOK)throw Error();localStorage.setItem(dataKey,JSON.stringify(saved));return true}catch{document.getElementById('storageWarning').hidden=false;return false}}
function toast(s,error=false){let t=$('feedback');(drawer.open?drawer:document.body).append(t);t.hidden=false;t.textContent=s;t.className=error?'error':'';clearTimeout(saveTimer);saveTimer=setTimeout(()=>{t.hidden=true},3500)}
function show(title,body){if($('feedback'))document.body.append($('feedback'));drawer.innerHTML=`<div class="drawerHead between"><h2 id="drawerTitle">${clean(title)}</h2>${btn('close',icon('close'),'','icon','Close')}</div><div class="drawerBody">${body}</div>`;if(!drawer.open)drawer.showModal();drawer.scrollTop=0}
function hide(){drawer.close()}
let jobs=[],companies=STATIC_COMPANIES,coverage=STATIC_COVERAGE,meta=STATIC_META,rawJobs=STATIC_JOBS;
const firm=n=>companies.find(c=>c.name===n),byId=id=>jobs.find(j=>j.id===id),health=n=>coverage.rows.find(x=>x.company===n)||{};
const closed=s=>['Rejected','Withdrawn','Offer declined','Offer accepted','Closed'].includes(s);
const stages=['Applied','Screening','Online assessment invited','Online assessment completed','HireVue invited','HireVue completed','PRVI invited','PRVI completed','Round 1 scheduled','Round 1 completed','Round 2 scheduled','Round 2 completed','Round 3 scheduled','Round 3 completed','Case / modelling test scheduled','Case / modelling test completed','Assessment centre scheduled','Assessment centre completed','Superday scheduled','Superday completed','Final interview scheduled','Final interview completed','Awaiting decision','Offer','Offer accepted','Offer declined','Rejected','Withdrawn','Closed'];
const interview=s=>/round [123]|superday|interview|assessment centre/i.test(s),test=s=>/hirevue|prvi|assessment|case|test/i.test(s);
const submitted=()=>jobs.filter(j=>app(j).applied);
const due=j=>j.deadline&&/employer/i.test(j.deadlineSource||'')&&Number(String(j.deadline).slice(0,4))<=new Date().getUTCFullYear()+5?date(j.deadline):'';
const archived=j=>!!j.scopeExcluded||!!(j.deadline&&diff(j.deadline)<0)||/\b2025\b/.test(j.title)||j.status==='not_in_latest_feed'||(due(j)&&diff(due(j))<0)||j.status==='closed'||(j.endDate&&diff(j.endDate)<0);
const recent=d=>!!d&&diff(d)>-7&&diff(d)<=0;
const fresh=j=>recent(j.firstSeenAt||j.firstSeen);
const recentDays=15;
const withinRecentWindow=d=>!!d&&diff(d)>=-(recentDays-1)&&diff(d)<=0;
const newRole=j=>!j.local&&(withinRecentWindow(posted(j))||withinRecentWindow(j.firstSeenAt||j.firstSeen));
const newRoleSort=(a,b)=>compare(posted(a)||date(a.firstSeenAt||a.firstSeen),posted(b)||date(b.firstSeenAt||b.firstSeen))||compare(a.firstSeenAt||a.firstSeen,b.firstSeenAt||b.firstSeen)||a.title.localeCompare(b.title);
const posted=j=>j.publishedAt&&!/external|assum/i.test(j.publicationDateSource||'')&&(j.source!=='curated'||/employer|official/i.test(j.publicationDateSource||'')||j.employerDate)?String(j.publishedAt).slice(0,10):'';
const compare=(a,b)=>String(b||'').localeCompare(String(a||''));
const shortPlace=j=>/dubai/i.test(j.location)&&/abu dhabi/i.test(j.location)?'Dubai / Abu Dhabi':/dubai/i.test(j.location)?'Dubai':/abu dhabi/i.test(j.location)?'Abu Dhabi':j.location||'Location unconfirmed';
const jdFieldLabel=(j,field)=>{const f=j.jdCheck?.fields?.[field];return ({not_disclosed:'Not disclosed',unavailable:j.jdCheck?.status==='verified'?'Date unclear':'JD inaccessible',pending:'JD check pending',verified:'Verified'})[f?.status]||((j.jdCheck?.status==='unavailable')?'JD inaccessible':'JD check pending')};
const jdDetailLabel=j=>({verified:'Official job description checked',unavailable:'Official JD inaccessible',pending:'JD check pending'})[j.jdCheck?.status]||'JD check pending';
const deadlineText=j=>due(j)?`<strong class="${diff(due(j))<=7?'urgent':''}">${when(due(j))}</strong><small>${diff(due(j))<0?'Passed':left(due(j))}</small>`:`<span class="sub">${clean(jdFieldLabel(j,'deadline'))}</span>`;
const isOnly=j=>/uae nationals?(?![ -]+preferred)/i.test(j.title)||/\b(?:uae nationals? only|uae nationality required|emiratis? only|emiratisation|emiratization|only (?:for )?uae nationals?)\b/i.test([j.title,...(j.eligibilityFlags||[]),j.description].join(' '))||/\((?:uae nationals?|emiratis?)\)/i.test(j.title);
function canonical(j){
 if(String(j.mirrorKey||'').startsWith('shared:'))return j.mirrorKey;
 if(j.company==='Roland Berger'&&/hema internship.*dubai/i.test(j.title))return 'Roland Berger|hema-dubai';
 const u=String(j.url||'').split('#')[0].replace(/\/$/,'');
 let match=u.match(/\.myworkdayjobs\.com\/.*_([\w-]+)$/i)||u.match(/\.tal\.net\/.*\/opp\/(\d+)/i)||u.match(/oraclecloud\.com\/.*\/job\/(\d+)/i);
 const t=j.title.toLowerCase().replace(/[^a-z0-9]/g,'');
 if(/^(Barclays|Citi)$/.test(j.company)&&/^(salestradingandstructuringoffcycle|corporatebankingfulltimeanalyst|equitycapitalmarketsplacement|servicesprogramanalyst)/.test(t))return j.company+'|'+t;
 return j.company.replace(/^PwC .*/,'PwC')+'|'+(j.mirrorKey||match?.[1]?.toLowerCase()||u||j.id)
}
const normalizedName=v=>String(v||'').normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const normalizedURL=v=>String(v||'').trim().split(/[?#]/)[0].replace(/\/+$/,'').toLowerCase();
const normalizedRef=v=>String(v||'').trim().toLowerCase();
const urlWorkdayRef=u=>normalizedURL(u).match(/\.myworkdayjobs\.com\/.*_([\w-]+)$/i)?.[1]||'';
const postingRefs=j=>new Set([j.requisitionId,urlWorkdayRef(j.url),...(j.listingAliases||[]).flatMap(x=>[x.ref,urlWorkdayRef(x.url)])].map(normalizedRef).filter(Boolean));
const postingURLs=j=>new Set([j.url,...(j.listingAliases||[]).map(x=>x.url)].map(normalizedURL).filter(Boolean));
function sameEmployer(a,b){
 const name=normalizedName(b.company),f=firm(a.company);
 return [a.company,...(f?.aliases||[])].map(normalizedName).includes(name)
}
// Resolve a tracked application without copying or modifying any private record.
// Exact requisitions and posting URLs outrank an unambiguous exact title without conflicting evidence.
function applicationFor(j){
 if(app(j).applied)return j;
 if(j.local)return null;
 const refs=postingRefs(j),urls=postingURLs(j);
 const local=submitted().filter(k=>k.local&&sameEmployer(j,k));
 const localRefs=k=>new Set([app(k).ref,...postingRefs(k)].map(normalizedRef).filter(Boolean));
 const conflicts=k=>refs.size&&localRefs(k).size&&![...localRefs(k)].some(r=>refs.has(r));
 const strong=local.filter(k=>!conflicts(k)&&([...localRefs(k)].some(r=>refs.has(r))||[...postingURLs(k)].some(u=>urls.has(u))));
 if(strong.length)return strong.length===1?strong[0]:null;
 const title=normalizedName(j.title);
 const matches=local.filter(k=>!conflicts(k)&&normalizedName(k.title)===title&&(!k.url||!j.url)&&(!k.location||!j.location||shortPlace(k)===shortPlace(j)));
 return matches.length===1&&jobs.filter(k=>!k.local&&sameEmployer(j,k)&&normalizedName(k.title)===title).length===1?matches[0]:null
}
function build(){
 const groups=new Map();
 for(const j of rawJobs){let k=canonical(j);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(j)}
 jobs=[];const seen=new Set();
 for(const g of groups.values()){
  g.sort((a,b)=>Number(!!b.mirrorPrimary)-Number(!!a.mirrorPrimary)||Number(!!due(b))-Number(!!due(a))||Number(!!posted(b))-Number(!!posted(a))||compare(b.firstSeen,a.firstSeen));
  const j={...g[0]}, ids=g.map(r=>r.id);
  j.listingAliases=g.map(r=>({url:r.url,ref:r.requisitionId}));
  ids.forEach(i=>seen.add(i));
  const latest=g.slice().sort((a,b)=>compare(a.lastSeenAt||a.lastSeen,b.lastSeenAt||b.lastSeen))[0];
  j.firstSeen=g.map(i=>date(i.firstSeenAt)||i.firstSeen).filter(Boolean).sort()[0]||'';
  j.firstSeenAt=g.map(i=>i.firstSeenAt||i.firstSeen).filter(Boolean).sort()[0]||'';
  if(latest.url&&latest.status==='active'&&!j.mirrorPrimary)j.url=latest.url;
  j.lastSeen=latest.lastSeen;j.lastSeenAt=latest.lastSeenAt;
  j.publishedAt=g.map(posted).filter(Boolean).sort()[0]||'';j.employerDate=!!j.publishedAt;
  j.description=g.map(i=>i.description||'').sort((a,b)=>b.length-a.length)[0];
  j.jdCheck=g.filter(i=>i.jdCheck).sort((a,b)=>compare(a.jdCheck.checkedAt||a.jdCheck.lastAttemptAt,b.jdCheck.checkedAt||b.jdCheck.lastAttemptAt))[0]?.jdCheck||j.jdCheck;
  j.eligibilityFlags=[...new Set(g.flatMap(i=>i.eligibilityFlags||[]))];
  if(g.some(i=>i.status==='active'))j.status='active';
  j.deadlineChangedAt=g.map(i=>i.deadlineChangedAt||'').sort().pop();
  j.boardSeenAt=g.map(i=>i.boardSeenAt||'').sort().pop();
  j.criteria=g.find(i=>i.criteria)?.criteria||{};
  j.duration=g.find(i=>i.duration)?.duration||'';
  j.startDate=g.find(i=>i.startDate)?.startDate||'';
  const active=ids.map(i=>[i,state('job:'+i)]).filter(([i,x])=>Object.keys(x).length).sort((a,b)=>Number(!!b[1].applied)-Number(!!a[1].applied)||Number(!!b[1].saved)-Number(!!a[1].saved));
  if(active.length){
   const x=edit(key(j));
   for(const [i,old] of active)if(i!==j.id){
    for(const [k,v] of Object.entries(old))if(!x[k]&&v)x[k]=v;
    if(old.notes&&x.notes&&!x.notes.includes(old.notes))x.notes+='\n'+old.notes;
    saved.mergedRecords ||= {};saved.mergedRecords[i]=old;delete saved.entries['job:'+i]
   }
  }
  jobs.push(j)
 }
 for(const [k,x] of Object.entries(saved.entries)){
  const id=k.slice(4);if(!k.startsWith('job:')||seen.has(id)||(!x.applied&&!x.saved&&!saved.custom[id]))continue;
  const label=id.replace(/-/g,' ').replace(/\b\w/g,c=>c.toUpperCase());
  const local=saved.custom[id]||x.jobSnapshot||{company:label.split(' ')[0],title:label.split(' ').slice(1).join(' ')||label,orphan:true};
  jobs.push({...local,id,local:true,eligibilityFlags:local.eligibilityFlags||[]})
 }
 for(const j of jobs)if((app(j).applied||app(j).saved)&&!j.local){
  const {id,company,title,location,url,programme,startDate,deadline,deadlineSource,publishedAt}=j;
  edit(key(j)).jobSnapshot={id,company,title,location,url,programme,startDate,deadline,deadlineSource,publishedAt}
 }
 persist()
}

const logoDomains={'Addepar':'addepar.com','Barclays':'barclays.com','Citi':'citi.com','FTI Consulting':'fticonsulting.com','FTI Capital Advisors':'fticapitaladvisors.com','MUFG':'mufg.jp','Point72':'point72.com','Roland Berger':'rolandberger.com','Teneo':'teneo.com','Bank of America':'bankofamerica.com','Boston Consulting Group':'bcg.com','Capgemini':'capgemini.com','Capgemini Invent':'capgemini.com','Fidelity International':'fidelityinternational.com','Goldman Sachs':'goldmansachs.com','Grant Thornton':'grantthornton.global','Houlihan Lokey':'hl.com','JPMorgan Chase':'jpmorganchase.com','JPMorgan':'jpmorgan.com','Jefferies':'jefferies.com','Julius Baer':'juliusbaer.com','Kearney':'kearney.com','Lazard':'lazard.com','McKinsey & Company':'mckinsey.com','Morgan Stanley':'morganstanley.com','PwC Consulting':'pwc.com','PwC Deals':'pwc.com','Schonfeld Strategic Advisors':'schonfeld.com','Standard Chartered':'sc.com','Wellington Management':'wellington.com','UBS':'ubs.com','Deutsche Bank':'db.com','HSBC':'hsbc.com','Crédit Agricole CIB':'ca-cib.com','Mirabaud':'mirabaud.com','Schroders':'schroders.com','EY-Parthenon':'ey.com','Bain & Company':'bain.com','Strategy&':'strategyand.pwc.com','Oliver Wyman':'oliverwyman.com','Deloitte Deals':'deloitte.com','KPMG Deal Advisory':'kpmg.com','Alvarez & Marsal':'alvarezandmarsal.com','Evercore':'evercore.com','Moelis & Company':'moelis.com','Rothschild & Co':'rothschildandco.com'};
function avatar(name){let bits=name.replace(/[^\p{L}\p{N} ]/gu,'').split(/\s+/).filter(Boolean);return clean((bits.length>1?bits.slice(0,2).map(b=>b[0]).join(''):name.slice(0,2)).toUpperCase())}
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

const logo=n=>{
 const d=logoDomains[n];
 return `<span class="logo" aria-hidden="true"><span>${avatar(n)}</span>${n==='MUFG'?'<svg width="27" height="27" viewBox="0 0 32 32"><circle cx="16" cy="16" r="15" fill="#d92630"/><circle cx="16" cy="16" r="9" fill="white"/><circle cx="16" cy="16" r="6" fill="#d92630"/></svg>':d?`<img alt="" loading="lazy" referrerpolicy="no-referrer" src="https://www.google.com/s2/favicons?domain=${encodeURIComponent(d)}&amp;sz=64">`:''}</span>`;
};
document.addEventListener('load',e=>{if(e.target.matches?.('.logo img')&&e.target.naturalWidth>12)e.target.classList.add('loaded')},true);
function track(j){
 const t=j.title;
 for(const [re,name] of [
 [/kyc|compliance|aml|audit|operations analyst|quality review|services program|client service|assurance|risk - it/i,'Operations & risk'],
 [/wealth|private bank/i,'Wealth management'],
 [/asset management.*sales|intermediary sales|sales internship/i,'AM distribution'],
 [/trading|ficc|\bstructuring|fixed income/i,'Markets'],
 [/real estate.*(analyst|investment|acquisit|advisory|feasibility|valuation)|(?:investment|development|acquisitions?) analyst.*(?:real estate|property)|property (?:investment|development|valuation|asset management)|feasibility analyst|development finance/i,'Real estate & development'],
 [/asset management|portfolio|investment (?:research|analyst|associate)|equity research/i,'Investing & research'],
 [/corporate.{0,8}investment banking|investment.{0,8}corporate banking/i,'CIB'],
 [/capital advisors|restructuring|financing solutions|debt advisory/i,'Debt advisory & restructuring'],
 [/m&a tax|tax advisory|forensic/i,'Tax & forensics'],
 [/investment banking|m&a|equity capital|debt capital|banking off cycle/i,'Investment banking'],
 [/credit|financing|corporate banking|commercial banking/i,'Corporate banking & credit'],
 [/deals|transaction advisory|due diligence|valuation/i,'Deals'],
 [/solutions consultant|strategic communication|architect|engineer|cloud|technology|data intern/i,'Other'],
 [/strategy|business analyst|management consulting|consultant|consulting/i,'Consulting'],
 [/treasury|financial planning|fp&a|corporate finance|corporate development|project finance|feasibility|financial analyst|finance analyst|development analyst/i,'Corporate finance'],
 [/hema internship/i,'Consulting']
 ])if(re.test(t))return name;
 return 'Other'
}
const priority=j=>{
 if(/manager|director|vice president|principal|senior (consultant|associate|business)|\bVP\b/i.test(j.title))return 4;
 const t=track(j);
 if(['Investment banking','Debt advisory & restructuring','Deals','Consulting'].includes(t))return 1;
 if(['CIB','Corporate banking & credit','Investing & research','Corporate finance','Real estate & development'].includes(t))return 2;
 if(['AM distribution','Wealth management','Markets'].includes(t))return 3;
 return 4
};
const intake=j=>/summer/i.test(j.title+' '+j.programme)?'Summer':/off.?cycle|long.term|seasonal|placement/i.test(j.title+' '+j.programme)?'Off-cycle':/intern/i.test(j.title+' '+j.programme)?'Internship':/graduate|full.time|rotational/i.test(j.title)?'Graduate / full-time':'Other';
const current=j=>!archived(j)&&!j.local;
const foundAt=j=>{let v=j.firstSeenAt||j.firstSeen;if(!v)return '—';if(!/T\d\d:\d\d/.test(v)||!Number.isFinite(Date.parse(v)))return when(v,true);let dt=new Date(v),minutes=Math.floor((Date.now()-dt.getTime())/60000);if(minutes>=0&&minutes<60)return (minutes===0?'Just now':minutes+' min ago');if(minutes>=60&&minutes<1440)return Math.floor(minutes/60)+' h ago';return new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Dubai',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',hour12:false}).format(dt)+' GST';};
const last=j=>[date(j.boardSeenAt),date(j.lastSeenAt),date(j.lastSeen)].sort().pop();
const live=j=>current(j)&&j.status==='active'&&recent(last(j));
const spring=j=>/^2027-0[234]/.test(j.startDate)||/(?:spring|february|march|april) 2027/i.test(j.title);
const summer=j=>intake(j)==='Summer'&&(j.title.includes('2027')||/^2027/.test(j.startDate));
const activeApps=()=>submitted().filter(j=>!closed(app(j).stage));
const caps={
 'Bank of America':[1,'EMEA student programmes · one office and division per year','https://careers.bankofamerica.com/en-us/students/application-process'],
 'Rothschild & Co':[7,'Student opportunities per recruiting cycle','https://www.rothschildandco.com/en/careers/students-and-graduates/faqs/'],
 'Goldman Sachs':[4,'Campus business and location combinations per recruiting year · check your programme','https://hdpc.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CampusHiring/job/183943']
};
const cycle=j=>app(j).cycle||j.title.match(/\b202[6-9]\b/)?.[0]||date(j.startDate).slice(0,4)||'';
function risks(j){
 let cap=caps[j.company], used=submitted().filter(k=>k.id!==j.id&&k.company===j.company&&(!cycle(k)||!cycle(j)||cycle(k)===cycle(j))),notes=[];
 if(used.length)notes.push(`${used.length} other application${used.length>1?'s':''} at this firm in the same or an unknown cycle. ${cap&&used.length>=cap[0]?'Possible application limit reached. ':''}Check programme exclusions before applying.`);
 const range=k=>{
  const start=app(k).start||k.startDate,end=app(k).end||k.endDate,duration=String(k.duration||'').match(/(\d+)\s*(months?|weeks?)/i);
  if(!start)return null;
  let d=new Date(start.slice(0,10));if(isNaN(d))return null;
  let a=d.getTime();
  if(end)return [a,Date.parse(end)];
  if(duration){if(duration[2].startsWith('week'))d.setUTCDate(d.getUTCDate()+7*Number(duration[1]));else d.setUTCMonth(d.getUTCMonth()+Number(duration[1]));return [a,d.getTime()-1]}
  return [a,a]
 };
 const a=range(j);
 for(let k of activeApps()){
  if(k.id===j.id)continue;
  const b=range(k);
  if((a&&b&&a[0]<=b[1]&&b[0]<=a[1])||(summer(j)&&summer(k)))notes.push(`Possible date conflict with ${k.company} · ${k.title}. Check exact commitments.`)
 }
 return {cap,used,notes}
}
function evaluate(j){
 const p=saved.profile,r=j.criteria||{},x=app(j),block=[],why=[...(j.eligibilityFlags||[])];
 if(isOnly(j))(p.national==='No'?block:why).push('Restricted to UAE nationals.');
 if(r.checkDegree)why.push('Confirm which degree counts before applying the graduation cutoff.');
 if(r.graduateBy||r.graduateFrom){
  let fail=!r.checkDegree&&p.grad&&((r.graduateBy&&p.grad>r.graduateBy)||(r.graduateFrom&&p.grad<r.graduateFrom));
  (fail?block:why).push(r.graduateFrom&&r.graduateBy?`Graduation window ${when(r.graduateFrom)} – ${when(r.graduateBy)}.`:r.graduateBy?'Complete the degree by '+when(r.graduateBy)+'.':'Graduate from '+when(r.graduateFrom)+'.')
 }
 let degree=r.degree||(/MBA intern/i.test(j.title)?'MBA':/undergraduate enrolment required/i.test(why.join(' '))?'Undergraduate':'');
 if(degree)(p.degree&&p.degree!==degree&&!(degree==='Masters'&&p.degree==='MBA')?block:why).push(`${degree} programme required.`);
 if(Array.isArray(r.degreeFields)&&r.degreeFields.length){
  const field=String(p.bachelorField||'').trim().toLowerCase(), allowed=r.degreeFields.map(s=>String(s).toLowerCase());
  (field&&!allowed.includes(field)?block:why).push('Specified bachelor’s fields: '+r.degreeFields.join(', ')+'.'+(!field?' Save your actual degree discipline to check eligibility.':''));
 }
 if(Number.isFinite(r.minYears)&&r.minYears>0){
  const known=p.years!==undefined&&p.years!=='';
  (known&&Number(p.years)<r.minYears?block:why).push('At least '+r.minYears+' years of relevant experience required.');
 }
 if(r.work)(p.rights==='No'?block:why).push('Check local work authorisation.');
 if(r.study)(p.study&&p.study!==r.study?block:why).push(`${r.study} year required.`);
 const desc=plain(j.description);
 if(/must be in your penultimate or final year/i.test(desc))(p.study&&['Earlier','Graduated'].includes(p.study)?block:why).push('Penultimate or final year of a degree required. Confirm whether postgraduate students qualify.');
 if(/penultimate or final year of university,? or a recent graduate/i.test(desc))why.push('Penultimate year, final year or recent graduate. Verify the recency window.');
 if(/final year of university or graduated/i.test(desc))why.push('Final-year student or graduate. Confirm which degree the employer assesses.');
 if(/candidate must be based in the United Arab Emirates/i.test(desc))why.push('UAE residence required.');
 if(/prior experience in mergers & acquisitions/i.test(desc))why.push('Prior M&A experience specified.');
 if(/regional or UAE experience is required/i.test(desc))why.push('Regional or UAE experience required.');
 if(/start date: ?immediate/i.test(desc))why.push('Immediate start requested.');
 if(/excellent english and arabic/i.test(desc))why.push('English and Arabic communication skills required.');
 const years=why.join(' ').match(/at least (\d+) years/i);
 if(years&&p.years!==''&&p.years!==undefined&&+p.years<+years[1])block.push('Experience below the published minimum.');
 if(j.startDate&&p.available&&p.available.slice(0,7)>j.startDate.slice(0,7))block.push('Start precedes your availability.');
 let result=block.length||x.decision==='Ineligible'?'Ineligible':x.decision==='Eligible'&&recent(x.checked)&&!archived(j)&&x.reviewVersion===(saved.profileVersion||0)?'Eligible':!live(j)?'Unverified':why.length||x.decision==='Possible'?'Possible':'Unverified';
 return {result,why:[...new Set([...block,...why])],block}
}
const grade=j=>evaluate(j).result;
const gradeTag=j=>tag(grade(j),{Eligible:'good',Ineligible:'red',Possible:'blue'}[grade(j)]||'');
const interesting=j=>current(j)&&!isOnly(j)&&!applicationFor(j)&&!app(j).hidden&&priority(j)<4&&grade(j)!=='Ineligible'&&(!(j.criteria?.degreeFields?.length)||!!saved.profile.bachelorField)&&(!(j.criteria?.minYears>=4)||saved.profile.years!==undefined&&saved.profile.years!=='');
const rank=(a,b)=>Number(live(b))-Number(live(a))||Number((summer(b)||spring(b))&&priority(b)<=2)-Number((summer(a)||spring(a))&&priority(a)<=2)||priority(a)-priority(b)||Number(!!due(b))-Number(!!due(a))||compare(posted(a)||a.firstSeen,posted(b)||b.firstSeen);
const addBtn=()=>btn('add',icon('plus',16)+' Add application','','primary');
const saveBtn=j=>btn('save',icon('bookmark',17),j.id,'icon'+(app(j).saved?' active':''),app(j).saved?'Remove bookmark':'Save role');
const identity=(j,tags='',place=true)=>`<div class="identity">${logo(j.company)}<div><div class="company">${clean(j.company)}${place?' · '+clean(shortPlace(j)):''}</div>${btn('role',clean(j.title),j.id,'titleBtn')}${tags?`<div class="tags">${tags}</div>`:''}</div></div>`;
function vacancy(j,home=false){
 const x=app(j),applied=applicationFor(j);
 const appliedTag=applied?btn('application','Applied '+icon('right',12),applied.id,'pill good appliedLink','Open your recorded application and notes'):gradeTag(j);
 const recentTags=newRole(j)?(withinRecentWindow(posted(j))?tag('New posting','good'):posted(j)?tag('Newly detected · older posting'):tag('Newly detected · date unconfirmed')):'';
 const dateTags=home&&tab==='New'?tag(posted(j)?'Published '+when(posted(j),true):'Publication unconfirmed')+tag('Detected '+when(j.firstSeenAt||j.firstSeen,true)):'';
 const t=tag(track(j),'blue')+appliedTag+(isOnly(j)?tag('UAE nationals only','red'):'')+(due(j)&&recent(j.deadlineChangedAt)?tag('Deadline updated','warn'):'')+(j.scopeExcluded?tag('Out of scope','warn'):archived(j)?tag('Archived','warn'):!live(j)?tag('Recheck','warn'):'')+(x.hidden?tag('Hidden'):'')+recentTags+dateTags;
 return `<div class="op ${home?'home':'full'}">${identity(j,t,home)}${home?'':`<div class="location role-location">${clean(shortPlace(j))}<small>${intake(j)}</small></div><div class="dateText role-published"><span class="mobile-caption">Published</span><strong>${posted(j)?when(posted(j),true):jdFieldLabel(j,'publishedAt')}</strong><small title="${clean(j.firstSeenAt||j.firstSeen||'')}">Detected ${clean(foundAt(j))}</small></div>`}<div class="dateText role-deadline"><span class="mobile-caption">Deadline</span>${deadlineText(j)}</div><div class="actions role-actions">${saveBtn(j)}${btn('role','Review',j.id,'act')}</div></div>`
}
let page='dashboard',tab='For you',q='',filters={},limit=40;
const chips=(arr,chosen,act='tab',cls='chips')=>`<div class="${cls}">${arr.map(t=>btn(act,clean(t==='New'?'New · 15 days':t),t,t===chosen?'selected':'')).join('')}</div>`;
const select=(id,title,arr)=>`<select aria-label="${clean(title)}" data-filter="${id}">${opts([['',title],...arr],filters[id]||'')}</select>`;
const metric=(a,b,i,c,id)=>btn('go',`<span class="statLabel">${clean(a)}</span><span class="tile ${c}">${icon(i,21)}</span><strong>${b}</strong>`,id,'stat');
const match=(...s)=>s.join(' ').toLowerCase().includes(q.toLowerCase().trim());
const views={'For you':interesting,New:newRole,'Summer 2027':j=>interesting(j)&&summer(j),'Closing soon':j=>interesting(j)&&due(j)&&diff(due(j))>=0&&diff(due(j))<=30,Saved:j=>app(j).saved};
const browseViews={'All current roles':j=>current(j)&&!isOnly(j)&&!app(j).hidden,'All recent detections':j=>!j.local&&withinRecentWindow(j.firstSeenAt||j.firstSeen),'Spring 2027':j=>interesting(j)&&spring(j),'National-restricted roles':j=>current(j)&&isOnly(j),'Recent deadline changes':j=>current(j)&&!!due(j)&&recent(j.deadlineChangedAt)&&!isOnly(j)&&!app(j).hidden,'Archived and hidden':j=>archived(j)||app(j).hidden};
const primaryTabs=Object.keys(views);
const statusLabels={verified_feed:'Verified feed',partial_feed:'Partial feed',deferred:'Deferred',failed:'Failed',not_configured:'Discovery only',stale:'Stale',awaiting_first_scan:'Awaiting first check'};
const stats=()=>Object.entries(statusLabels).map(([k,n],i)=>[k,n,coverage.rows.filter(r=>r.monitoringStatus===k).length,['#15735b','#649cd2','#edb25e','#d97f77','#dde4eb','#b9a4d0','#b4c7cf'][i]]).filter(r=>r[2]);
function monitor(){
 let rows=stats(),late=overdueFirms().length;
 const verified=coverage.rows.filter(r=>r.monitoringStatus==='verified_feed').length,partial=coverage.rows.filter(r=>r.monitoringStatus==='partial_feed').length,remaining=companies.length-verified-partial;
 return `<section class="panel pad"><div class="between"><h2>Feed coverage</h2>${btn('health','Details '+icon('right',13),'','plain textlink')}</div><p class="space"><strong>${coverage.employersAttempted??'—'}/${companies.length}</strong> employers attempted · <strong>${coverage.employersAttempted24h??'—'}</strong> in last 24h</p><p><strong>${verified}</strong> verified configured feeds · <strong>${partial}</strong> partial · <strong>${remaining}</strong> awaiting, deferred, failed or discovery-only</p><p class="space">Attempts are not full vacancy coverage. Even a verified configured feed can miss a separate employer board.</p><p><a class="textlink" href="employer-review.html">Initial 180-employer audit</a> · <a class="textlink" href="role-discovery.html">Role-first expansion & alert cadence</a></p>${late?btn('stale',icon('clock',15)+late+' Tier 1 checks overdue '+icon('right',14),'','lateCheck'):''}<div class="pbar">${rows.map(([,,n,c])=>`<i style="--color:${c};width:${100*n/companies.length}%"></i>`).join('')}</div>${rows.map(([k,t,n,c])=>`<button class="plain dl" style="width:100%" data-act="coverage" data-id="${k}"><span><i class="dot" style="--color:${c}"></i>${t}</span><b>${n}</b></button>`).join('')}</section>`
}
function tasks(){
 let arr=[];
 for(let j of jobs){
  let x=app(j);
  if(x.applied&&!closed(x.stage)){
   for(let [d,t] of [[x.followdate,'Follow up'],[x.deadline,'Assessment due'],[x.interviewDate,'Interview']])if(d&&Number.isFinite(diff(d)))arr.push([d,j.company,t+' · '+j.title,'role',j.id])
  }else if(!x.applied&&due(j)&&(interesting(j)||x.saved)&&diff(due(j))>=0)arr.push([due(j),j.company,'Apply by · '+j.title,'role',j.id])
 }
 for(let c of companies){let x=state(fkey(c));if(x.next)arr.push([x.next,c.name,'Check employer board','firm',c.id])}
 for(let x of saved.contacts)if(x.next)arr.push([x.next,x.name,'Reconnect · '+x.company,'contact',x.id]);
 return arr.sort((a,b)=>a[0].localeCompare(b[0]))
}
function timeline(arr){
 return `<div class="timeline">${arr.map(([d,n,t,a,id])=>btn(a,`<span class="cal"><small>${when(d).split(' ')[1]}</small>${Number(d.slice(8,10))}</span><span><strong>${clean(n)}</strong><small>${clean(t)}${diff(d)<1?' · '+left(d):''}</small></span>`,id,'plain')).join('')||empty('Nothing due','Add follow-ups to your applications.')}</div>`
}
function nextActions(){
 const rows=activeApps().map(j=>{
  const x=app(j),stage=x.stage||'Applied',scheduled=/invited|scheduled/i.test(stage),prepping=test(stage)||interview(stage);
  if(scheduled&&prepping)return {j,label:x.action||('Prepare · '+stage),action:'prepare',order:0};
  if(x.action)return {j,label:x.action,action:'edit',order:1};
  if(x.followdate&&diff(x.followdate)<=7)return {j,label:'Review follow-up',action:'edit',order:2};
  if(!x.followdate&&!x.interviewDate&&!x.deadline&&/applied|screening|completed|awaiting/i.test(stage))return {j,label:'Review status and set a follow-up',action:'edit',order:3};
  return null
 }).filter(Boolean).sort((a,b)=>a.order-b.order||diff(app(a.j).interviewDate||app(a.j).deadline||app(a.j).followdate)-diff(app(b.j).interviewDate||app(b.j).deadline||app(b.j).followdate));
 return rows.slice(0,4).map(({j,label,action})=>`<div class="line separate"><div>${btn(action,clean(j.company)+' · '+clean(label),j.id,'titleBtn')}<small>${clean(j.title)} · ${clean(app(j).stage||'Applied')}</small></div>${btn(action,icon('right',16),j.id,'icon','Open next action')}</div>`).join('')||empty('No application actions','Log an application to surface your next steps.',addBtn())
}
function dashboard(){
 let list=jobs.filter(views[tab]||interesting).sort(tab==='New'?newRoleSort:rank),todo=tasks(),dueSoon=todo.filter(([d])=>diff(d)<=7),focus=dueSoon.length?dueSoon:todo;
 return heading('Today',new Date(today()+'T12:00:00Z').toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',year:'numeric',timeZone:'Asia/Dubai'})+'  ·  Dubai & Abu Dhabi',addBtn())+
 `<div class="metrics">${metric('New roles · 15 days',jobs.filter(views.New).length,'layers','','New')}${metric('Summer 2027',jobs.filter(views['Summer 2027']).length,'bookmark','blue','Summer 2027')}${metric('Active applications',activeApps().length,'brief','indigo','Active')}${metric('Due or overdue',dueSoon.length,'calendar','amber','Agenda')}</div>
 <div class="grid"><div class="stack"><section class="panel">${section(tab==='New'?`New roles · ${list.length} in 15 days`:'Priority roles',btn('go','View all '+icon('right',14),tab,'plain textlink'))}${chips(primaryTabs,tab,'tab','tabs')}${(tab==='New'?list:list.slice(0,7)).map(j=>vacancy(j,true)).join('')||empty('No matches here','Try Opportunities or check employers that need a manual scan.')}<div class="quick">${tab==='New'?'All captured roles published or first detected in the last 15 Dubai calendar days, including applied, hidden, restricted and archived roles. Ordered by publication date (detection date when not known).':'Ranked by role fit and recent board evidence. Publication and detection are separate.'} <a class="textlink" href="role-discovery.html">Discovery & coverage</a></div></section><section class="panel">${section('Application next actions',btn('go','Applications '+icon('right',14),'Active','plain textlink'))}${nextActions()}<div class="quick">Your local application records determine these suggestions. No dates or stages are assumed.</div></section></div><aside class="stack"><section class="panel">${section(dueSoon.length?'Due or overdue · next 7 days':'Coming up',btn('agenda','Calendar '+icon('right',13),'','plain textlink'))}${timeline(focus.slice(0,5))}</section><section class="panel pad"><h2>Programmes & networking</h2><p class="space">Insight weeks, selective workshops, case competitions and networking dates.</p><a class="btn" href="events.html">Browse programmes ${icon('right',14)}</a></section>${monitor()}</aside></div>`
}
function openings(){
 const scope=browseViews[filters.scope],view=scope||views[tab]||interesting;
 let list=jobs.filter(view).filter(j=>match(j.title,j.company,track(j),j.location,j.requisitionId)&&(!filters.track||track(j)===filters.track)&&(!filters.type||intake(j)===filters.type)&&(!filters.grade||grade(j)===filters.grade)&&(!filters.city||shortPlace(j).includes(filters.city)));
 let sort={'Recent publication / detection':newRoleSort,'Publication date':(a,b)=>compare(posted(a),posted(b))||compare(a.firstSeenAt||a.firstSeen,b.firstSeenAt||b.firstSeen),'First detected':(a,b)=>compare(a.firstSeenAt||a.firstSeen,b.firstSeenAt||b.firstSeen),'Deadline':(a,b)=>diff(due(a))-diff(due(b))||rank(a,b),'CV match':(a,b)=>(CareerCV.score(b).score??-1)-(CareerCV.score(a).score??-1)};
 const defaultSort=tab==='New'&&!scope?'Recent publication / detection':scope?'Publication date':tab==='Closing soon'?'Deadline':'Recommended';
 list.sort(sort[filters.order||defaultSort]||rank);
 const expanded=filters.moreOpen||filters.scope||filters.type||filters.grade||filters.city;
 return heading('Opportunities',tab==='New'&&!scope?'All captured roles published or first detected over the last 15 Dubai calendar days. Applied roles link to your saved application and notes.':'Official postings, role fit and deadlines. Confirm eligibility before applying.',addBtn())+`<section class="panel opportunity-panel"><div class="filterBar opportunity-tabs">${chips(primaryTabs,scope?'':tab,'tab','chips opportunity-chips')}${btn('reset',list.length+' roles · Reset','','plain textlink results-count')}</div><div class="filters opportunity-search">${search('Role, employer or reference',q)}${select('track','All disciplines',[...new Set(jobs.map(track))].sort())}${select('order','Sort · '+defaultSort,['Recommended',...Object.keys(sort)].filter(v=>v!==defaultSort))}</div><div class="filterBar extra-filterbar"><details id="extraFilters" ${expanded?'open':''}><summary>More filters${filters.scope?' · '+clean(filters.scope):''}</summary><div class="filters" style="padding:0">${select('scope','Browse other roles',Object.keys(browseViews))}${select('type','All programmes',[...new Set(jobs.map(intake))])}${select('city','All cities',['Dubai','Abu Dhabi'])}${select('grade','Eligibility',['Eligible','Possible','Ineligible','Unverified'])}</div></details></div><div class="colheads"><span>Company & role</span><span>Location</span><span>Published / detected</span><span>Deadline</span><span>Actions</span></div>${(tab==='New'&&!scope?list:list.slice(0,limit)).map(j=>vacancy(j)).join('')||empty('No matching roles','Try another filter or check the employer directory.')}${tab==='New'&&!scope?'':more(list)}</section>`
}
function more(list){return list.length>limit?`<div class="quick">${btn('more',`Show more · ${list.length-limit} remaining`)}</div>`:''}


const stageOptions=x=>opts(x.stage&&!stages.includes(x.stage)?[x.stage,...stages]:stages,x.stage||'Applied');
const inHistory=(x,pred)=>[x.stage,...(x.history||[]).map(e=>e.stage)].some(s=>pred(s||''));
function setStage(x,stage){
 x.history ||= [];
 if(x.stage&&x.stage!==stage&&!x.history.length)x.history.push({stage:x.stage,at:x.updated||x.date||''});
 if(x.stage!==stage)x.history.push({stage,at:today()});
 if(x.stage!==stage&&/completed/i.test(stage)){
  if(interview(stage))x.interviewDate='';
  if(test(stage))x.deadline=''
 }
 x.stage=stage;x.updated=today()
}
function applications(){
 const all=submitted(),active=activeApps();
 let groups={All:()=>true,Active:x=>!closed(x.stage),Assessments:x=>inHistory(x,test),Interviews:x=>inHistory(x,interview),'Follow up':x=>!closed(x.stage)&&diff(x.followdate)<=7,Offers:x=>inHistory(x,s=>/^Offer/.test(s)),Closed:x=>closed(x.stage)};
 const count=f=>all.filter(j=>inHistory(app(j),f)).length;
 const list=all.filter(j=>groups[tab](app(j))&&match(j.title,j.company,app(j).ref,app(j).notes,app(j).stage)).sort((a,b)=>filters.sort==='Next follow-up'?diff(app(a).followdate)-diff(app(b).followdate):compare(app(a).date,app(b).date));
 const entered=count(interview);
 return heading('Applications','Only on this browser · '+all.length+' recorded · '+(all.length?Math.round(entered*100/all.length)+'% reached a live interview':'Log a submission to track progress'),btn('backup','Back up')+addBtn())+
 `<div class="metrics">${metric('Active',active.length,'brief','','Active')}${metric('Assessments',count(test),'layers','blue','Assessments')}${metric('Interviews',entered,'people','indigo','Interviews')}${metric('Offers',count(s=>/^Offer/.test(s)),'tick','amber','Offers')}</div>
 <section class="panel"><div class="filters">${search('Find an application',q)}${select('stage','All stages',stages)}${select('sort','Most recent',['Next follow-up'])}</div><div class="filterBar">${chips(Object.keys(groups),tab)}${btn('reset','Reset filters','','plain textlink')}</div><div class="colheads apphead"><span>Company & role</span><span>Applied</span><span>Update stage</span><span>Follow-up</span><span>Details</span></div>${list.filter(j=>!filters.stage||app(j).stage===filters.stage).map(j=>{
 let x=app(j);
 return `<div class="app">${identity(j,x.cv?tag(x.cv):'')}<div class="dateText">${when(x.date,true)}<small>${elapsed(x.date)}</small></div><select class="${closed(x.stage)?'closed':''}" aria-label="Application stage at ${clean(j.company)}" data-stage="${clean(j.id)}">${stageOptions(x)}</select><div class="dateText">${closed(x.stage)?'Closed':x.followdate?when(x.followdate,true)+`<small class="${diff(x.followdate)<=0?'urgent':''}">${left(x.followdate)}</small>`:btn('edit','Set date',j.id,'plain textlink')}</div><div class="actions">${btn('edit','Edit',j.id,'act')}${btn('role',icon('right',15),j.id,'icon','Review role')}</div></div>`
 }).join('')||empty(all.length?'No matching applications':'Your tracker is private',all.length?'Select another stage or clear your filters.':'Add a submission here or select “Log application” on a role.',all.length?'':addBtn())}<div class="quick">Totals use recorded stage history. Use the dropdown to change a stage, or Edit to update dates, contacts, notes and CV versions.</div></section>`
}
function editApp(j){
 const x=j?app(j):{},custom=!j||j.local,id=j?.id||'';
 let details=custom?`<datalist id="firms">${companies.map(c=>`<option value="${clean(c.name)}"></option>`).join('')}</datalist>${fld('company','Employer',j?.company,'text',false,'list="firms" required')}${fld('location','Location',j?.location||'Dubai')}${fld('title','Role',j?.title,'text',true,'required')}${fld('url','Employer posting URL (optional)',j?.url,'url',true)}`:'';
 show(x.applied?'Edit application':'Log application',`${j?identity(j):''}<form data-form="application" data-id="${clean(id)}" class="formgrid">${details}${fld('date','Date applied',x.date||today(),'date',false,`required max="${today()}"`)}<label>Stage<select name="stage">${stageOptions(x)}</select></label>${fld('cycle','Recruitment cycle',x.cycle||(j?cycle(j):''),'text',false,'placeholder="e.g. 2027"')}${fld('ref','Job reference',x.ref||j?.requisitionId)}${fld('cv','CV version',x.cv)}${fld('recruiter','Contact',x.recruiter)}${fld('followdate','Next follow-up',x.followdate,'date')}${fld('interviewDate','Interview',x.interviewDate,'date')}${fld('deadline','Assessment due',x.deadline,'date')}${fld('action','Next action',x.action)}${fld('start','Exact start',x.start||(j?.startDate?.length===10?j.startDate:''),'date')}${fld('end','Exact end',x.end||j?.endDate,'date')}${fld('notes','Notes & feedback',x.notes,'area',true)}
 <div class="wide actions"><button class="primary">Save application</button>${btn('close','Cancel')}${x.applied?btn('unlog','Remove from tracker',id,'plain warnText'):''}</div></form>
 ${(x.history||[]).length?`<section><h3>Stage history</h3>${[...x.history].reverse().map(h=>dl(h.stage,when(h.at,true))).join('')}</section>`:''}`)
}
function role(j){
 let x=app(j),linked=applicationFor(j),a=linked?app(linked):{}, {cap,notes}=risks(j),e=evaluate(j),c=firm(j.company);
 show('Role details',`<div>${identity(j,tag(track(j),'blue')+gradeTag(j))}</div>
 <div class="actions">${link(j.url,j.local?'Saved link':'Employer posting','btn primary')}${linked?btn('application','View application & notes',linked.id):btn('edit','Log application',j.id)}${saveBtn(j)}</div>
 ${linked?`<div class="notice">${clean(a.stage||'Applied')} · Applied ${when(a.date,true)}${a.action?'<br>'+clean(a.action):''}</div>`:''}
 ${!live(j)?`<div class="notice amber">${archived(j)?'Archived or past deadline.':j.local?'Personal record.':'No recent confirmation.'} Verify availability directly with the employer.</div>`:''}
 ${notes.map(n=>`<div class="notice amber">${clean(n)}</div>`).join('')}
 <section><h3>Dates & evidence</h3>${j.scopeExcluded?`<p>${clean(j.scopeExcludeReason||'Outside target scope.')}</p>`:''}${dl('Published',posted(j)?when(posted(j),true):jdFieldLabel(j,'publishedAt'))}${dl('First detected',when(j.firstSeen,true))}${dl('Last seen',when(last(j),true))}${dl('Application deadline',due(j)?when(due(j),true):jdFieldLabel(j,'deadline'))}${dl('JD evidence',jdDetailLabel(j))}${j.jdCheck?.checkedAt?dl('JD last read',when(j.jdCheck.checkedAt,true)):''}${j.jdCheck?.lastAttemptAt?dl('JD last attempted',when(j.jdCheck.lastAttemptAt,true)):''}${j.jdCheck?.sourceUrl?`<p>${link(j.jdCheck.sourceUrl,'Official JD evidence','textlink')}</p>`:''}${j.jdCheck?.status==='unavailable'&&j.jdCheck?.error?`<small>${clean(j.jdCheck.error)}</small>`:''}${dl('Start',when(j.startDate,true))}${dl('Duration',j.duration||'Unconfirmed')}${j.requisitionId?dl('Requisition',j.requisitionId):''}${j.note?`<p class="space">${clean(j.note)}</p>`:''}<div class="actions">${link(j.deadlineUrl||j.boardUrl,'Employer board','textlink')}${c?btn('firm','Employer details',c.id,'plain textlink'):''}</div></section>
 <section><div class="between"><h3>Eligibility</h3>${gradeTag(j)}</div><p>${e.result==='Eligible'?'You marked the requirements as met on '+when(x.checked,true)+'.':e.result==='Ineligible'?'A recorded restriction or your own review indicates a mismatch.':'Check the live description for enrolment, graduation, work rights, experience and dates.'}</p><ul>${e.why.map(v=>`<li>${clean(v)}</li>`).join('')}</ul>
 <div class="notice space">${cap?`Application limit · ${cap[0]}<br>${clean(cap[1])}. ${link(cap[2],'Check scope','textlink')}`:'Application cap unknown. Check the employer’s policy before submitting a second application.'}</div>
 <form class="formgrid" data-form="decision" data-id="${clean(j.id)}">${fld('decision','Your review',x.decision||'Unverified',['Unverified','Possible','Eligible','Ineligible'])}<label>Profile<a href="#notes" class="textlink">Edit private criteria ${icon('right',12)}</a></label>${fld('evidence','Requirement or question to verify',x.evidence,'area',true)}<div class="wide actions"><button>Save review</button><small>Only mark eligible after checking all requirements. Recheck after 7 days.</small></div></form></section>
 ${plain(j.description)?`<details><summary>Captured job description</summary><p>${clean(plain(j.description))}</p></details>`:''}
 <section>${CareerCV.panel(j,clean)}</section>
 <div class="actions">${btn('prepare','Interview prep',j.id)}${btn('contactFor','Add contact',j.company)}${btn('dismiss',x.hidden?'Restore':'Hide role',j.id,'plain textlink')}</div>`)
}
const firmById=id=>companies.find(c=>c.id===id);
const fkey=c=>'firm:'+c.id;
const coverageTag=c=>{let k=health(c.name).monitoringStatus;if(staleFirm(c)&&['verified_feed','partial_feed'].includes(k))k='stale';return tag(statusLabels[k]||'Discovery only',k==='verified_feed'?'good':k==='partial_feed'?'blue':k==='failed'?'warn':'')};

const tiers=[
  {id:1,label:'Core targets',hint:'Investment banking, strategy, deals and private capital'},
  {id:2,label:'Related finance & advisory',hint:'Corporate banking, private credit, ratings and consulting'},
  {id:3,label:'Broader finance',hint:'Investing, markets, wealth and corporate finance'},
  {id:4,label:'Specialist firms',hint:'Research platforms, technology and specialist consulting'}
];
function firmClass(c){
 const override=Number(state('firm:'+c.id).tier);
 return [c.peerGroup||c.category, (override>=1&&override<=4?override:c.searchTier)||4]
}
const staleFirm=c=>{
 let r=health(c.name),lastOK=r.lastSuccessAt||(r.boards||[]).map(b=>b.lastSuccessAt||'').sort().pop();
 return !lastOK||!Number.isFinite(Date.parse(lastOK))||Date.now()-Date.parse(lastOK)>86400000
};
const overdueFirms=()=>companies.filter(c=>firmClass(c)[1]===1&&staleFirm(c));
function companyCard(c){
 let x=state(fkey(c)),h=health(c.name);
 const count=jobs.filter(j=>j.company===c.name&&live(j)&&!isOnly(j)&&priority(j)<4).length;
 const lastOK=h.lastSuccessAt||(h.boards||[]).map(b=>b.lastSuccessAt||'').sort().pop();
 return `<article class="coCard"><div class="identity">${logo(c.name)}<div>${btn('firm',clean(c.name),c.id,'titleBtn')}<small>${count?`${count} recent role${count===1?'':'s'}`:lastOK?'Last listing check '+when(lastOK,true):h.lastAttemptAt?'Attempted '+when(h.lastAttemptAt,true):'Awaiting first attempt'}</small></div></div>${btn('star',icon('bookmark',17),c.id,'icon'+(x.saved?' active':''),(x.saved?'Unsave ':'Save ')+c.name)}<div class="coMeta">${coverageTag(c)}${link(c.url,'Careers','textlink')}</div></article>`
}
function tierGroup(t,list,expanded){
 if(!list.length)return '';
 let groups=new Map();
 for(const c of list){let g=firmClass(c)[0];if(!groups.has(g))groups.set(g,[]);groups.get(g).push(c)}
 return `<details class="tierPanel panel tone${t.id}" data-section="${t.id}" ${expanded?'open':''}><summary><span class="tBadge">Tier ${t.id}</span><div><h2>${t.label}</h2><small>${t.hint}</small></div><strong>${list.length}</strong>${icon('down',16)}</summary>${[...groups].map(([label,arr])=>`<section class="peer"><h3>${clean(label)} <span>${arr.length}</span></h3><div class="firmGrid">${arr.map(companyCard).join('')}</div></section>`).join('')}</details>`
}
const expandedTiers=new Set([1]);
document.addEventListener('toggle',e=>{
 const t=e.target;if(!t.dataset?.section||!t.isConnected||q||filters.tier||filters.cat||filters.coverage||tab!=='All firms')return;
 const id=Number(t.dataset.section);if(t.open)expandedTiers.add(id);else expandedTiers.delete(id)
},true);
function directory(){
 const list=companies.filter(c=>match(c.name,c.category,c.fit,firmClass(c)[0],...c.aliases||[])&&(!filters.cat||c.category===filters.cat)&&(!filters.coverage||health(c.name).monitoringStatus===filters.coverage)&&(tab==='All firms'||tab==='Saved'&&state(fkey(c)).saved||tab==='Needs checking'&&health(c.name).monitoringStatus!=='verified_feed'||tab==='Overdue'&&staleFirm(c))).sort((a,b)=>a.groupOrder-b.groupOrder||a.name.localeCompare(b.name));
 const sets=tiers.map(t=>list.filter(c=>firmClass(c)[1]===t.id)),n=Number(filters.tier||0);
 const showAll=!!(q||filters.cat||filters.coverage||n||tab!=='All firms');
 const total=n?sets[n-1].length:list.length;
 return heading('Companies by tier','Priorities for a UAE finance and strategy search. Open a company to change its tier privately.',btn('health','Feed coverage'))+
 `<section class="tierNav" aria-label="Filter by tier">${tiers.map((t,i)=>`<button type="button" class="tone${t.id} ${n===t.id?'chosen':''}" data-act="tier" data-id="${t.id}" aria-pressed="${n===t.id}"><span>Tier ${t.id}</span><strong>${sets[i].length}</strong><b>${t.label}</b></button>`).join('')}</section>
 <section class="panel dirTools"><div class="filters">${search('Find a company or group',q)}${select('cat','All sectors',[...new Set(companies.map(c=>c.category))].sort())}${select('coverage','All feed statuses',Object.entries(statusLabels))}${btn('reset','Reset','','plain textlink')}</div><div class="filterBar">${chips(['All firms','Saved','Needs checking','Overdue'],tab)}<div class="actions"><span class="sub">${total} companies</span>${n?btn('tier','Show all tiers','','plain textlink'):showAll?'':btn('expandTiers',expandedTiers.size===4?'Collapse all':'Expand all','','plain textlink')}</div></div></section>
 <div class="stack tiers">${total?tiers.map((t,i)=>!n||n===t.id?tierGroup(t,sets[i],showAll||expandedTiers.has(t.id)):'').join(''):empty('No matching companies','Change the tier or reset the filters.',btn('reset','Reset filters'))}</div>`
}

function company(c){
 let x=state(fkey(c)),h=health(c.name),g=GUIDES[c.category]||{},list=jobs.filter(j=>current(j)&&j.company===c.name&&!isOnly(j));
 show(c.name,`<div class="identity">${logo(c.name)}<div><h2>${clean(c.name)}</h2><p>${clean(firmClass(c)[0])}</p></div></div><div class="actions">${link(c.url,'Official careers','btn primary')}${btn('star',x.saved?'Unsave firm':'Save firm',c.id)}${btn('contactFor','Add contact',c.name)}</div>
 <label>My priority tier<select data-change-tier="${clean(c.id)}">${opts([['','Default · Tier '+c.searchTier],...tiers.map(t=>[String(t.id),'Tier '+t.id+' · '+t.label])],x.tier||'')}</select></label><section><h3>${clean(c.category)}</h3><p>${clean(c.fit||g.about)}</p><p class="space">${clean(g.prep)}</p>
 ${list.map(j=>btn('role',clean(j.title)+' '+icon('right',14),j.id,'plain line')).join('')||'<p>No unrestricted roles captured. Check the employer site.</p>'}</section>
 <section><div class="between"><h3>Source checks</h3>${coverageTag(c)}</div><p><a class="textlink" href="${c.discoveryLane?'role-discovery.html':'employer-review.html'}#${encodeURIComponent(c.id)}">Employer review record</a></p>${(h.boards||[]).map(b=>`<div class="space">${link(b.url,b.board||'Board','textlink')}<p>${clean(b.status)}${b.fastPriority?' · Fast lane':''} · Last success ${when(b.lastSuccessAt,true)}</p><small>${clean(b.error)}</small></div>`).join('')||'<p>No dedicated ATS feed configured.</p>'}<div class="space"><p><strong>Automated fallback</strong> · ${clean(h.discoveryStatus||'Awaiting audit')}</p><small>Last attempt ${when(h.lastAttemptAt,true)} · Last listing evidence ${when(h.lastSuccessAt,true)}${h.nextRetryAt?' · Next retry '+when(h.nextRetryAt,true):''}</small>${h.discoveryError?`<small>${clean(h.discoveryError)}</small>`:''}${(h.discoveryRoutes||[]).slice(0,5).map(r=>`<div>${link(r.url,clean(r.provider||'Official route'),'textlink')} <small>${clean(r.evidence||'Discovered route; verification required')}</small></div>`).join('')}</div></section>
 <form data-form="company" data-id="${clean(c.id)}" class="formgrid">${fld('check','Last manual check',x.check,'date')}${fld('next','Next check',x.next,'date')}${fld('notes','Private notes',x.notes,'area',true)}<button>Save notes</button></form>`)
}
function healthPanel(){
 show('Feed coverage',`<p>Latest run ${when(meta.lastAttemptAt,true)} · ${meta.feedsAttemptedLastRun??'—'} of ${meta.configuredFeeds} sources attempted. Counts show last recorded evidence. A successful feed can still omit other recruitment programmes.</p>${monitor()}<section><h3>How to read these results</h3><p>Attempted counts include scheduled official feed and career-page discovery attempts, whether successful or blocked. Verified means a configured board was fully read; partial covers selected boards, pages or keywords. Discovery-only firms have automated career-page checks but lack a verified board. An inaccessible page is unknown, not zero vacancies. Overdue means no successful vacancy-list evidence in 24 hours. Open any employer for last attempt, evidence, discovered routes and retries.</p><p class="space">For you favours recent board evidence and deal or strategy work. Nationality-restricted and archived roles are accessible under More filters. The New view includes every captured posting or first detection in the last 15 calendar days, not just recommended roles. “Possible” means there are requirements to check. “Eligible” requires your confirmation.</p></section>`)
}


const contacts=()=>heading('Networking','Keep a private record of conversations, introductions and follow-ups.',btn('contact',icon('plus',15)+' Add contact','','primary'))+
 `<section class="panel"><div class="filters">${search('Name, employer or team',q)}${select('status','All contacts',['Researching','Introduced','Contacted','Replied','Met','Stay in touch'])}</div>`+
 (saved.contacts.filter(c=>match(c.name,c.company,c.team,c.notes)&&(!filters.status||filters.status===c.status)).sort((a,b)=>diff(a.next)-diff(b.next)).map(c=>`<div class="contact separate"><div class="identity"><span class="logo">${avatar(c.name)}</span><div>${btn('contact',clean(c.name),c.id,'titleBtn')}<small>${clean([c.company,c.team].filter(Boolean).join(' · '))}</small></div></div><div class="dateText">${tag(c.status,'blue')}<small>${clean(c.source)}</small></div><div class="dateText">${when(c.next,true)}<small>${c.next?left(c.next):'No follow-up'}</small></div>${btn('contact','Edit',c.id)}</div>`).join('')||empty('No contacts here','Save a contact after an event or link a conversation to an employer.'))+'</section>';
function contact(id='',name=''){
 const c=saved.contacts.find(c=>c.id===id)||{};
 show(c.id?'Edit contact':'New contact',`<form data-form="contact" data-id="${clean(c.id)}" class="formgrid">${fld('name','Name',c.name,'text',false,'required')}${fld('company','Employer',c.company||name)}${fld('team','Team & role',c.team)}${fld('status','Relationship',c.status,['Researching','Introduced','Contacted','Replied','Met','Stay in touch'])}${fld('source','Source',c.source,['Employer confirmed','Direct conversation','Public profile','Unconfirmed'].reverse())}${fld('url','Reference URL',c.url,'url')}${fld('last','Last contact',c.last,'date')}${fld('next','Follow up',c.next,'date')}${fld('notes','Context and next question',c.notes,'area',true)}
 <div class="wide actions"><button class="primary">Save contact</button>${c.id?btn('removeContact','Delete',c.id,'plain warnText'):''}</div></form><p>Names and notes stay in this browser. No messages are sent.</p>`)
}
const topics={
 'Banking':['Link the three statements after a change in depreciation.','Explain enterprise value, equity value and the bridge between them.','Build a DCF. Defend the discount rate and test the terminal assumptions.','Walk through a recent GCC deal, its valuation and buyer rationale.'],
 'Debt advisory':['Size debt using cash flow, interest cover and leverage.','Build a 13-week liquidity forecast and stress delayed collections.','Compare a refinancing, covenant amendment and debt-for-equity swap.','Calculate creditor recoveries across senior and junior tranches.'],
 'Consulting':['Clarify the objective. Structure a regional market entry case.','Estimate market size using two independent methods.','Separate volume, mix and margin effects in a profitability case.','Deliver a 60-second recommendation with risks and next steps.'],
 'Investing':['Pitch a security with a catalyst and a downside case.','Compare the strategy with a suitable benchmark.','Explain the impact of higher interest rates on portfolio risk.','Identify a client constraint and explain the trade-off.'],
 'Corporate finance':['Bridge budget to actual cash flow and isolate the largest drivers.','Model a working capital stress and funding gap.','Compare two projects using NPV and sensitivities.','Explain the investment decision to an operating manager.']
};
const topicFor=j=>({'Debt advisory & restructuring':'Debt advisory',Consulting:'Consulting','Investing & research':'Investing','AM distribution':'Investing','Wealth management':'Investing','Corporate finance':'Corporate finance'})[track(j)]||'Banking';
function prepare(j){
 const t=j?topicFor(j):tab,id=j?'role:'+j.id:'topic:'+t,x=saved.prep[id]||{};
 let questions=['Prepare a 90-second introduction and explain why this team in the UAE.','Prepare examples of a tight deadline, a disagreement and a mistake.',...topics[t],'Run a timed mock. Record weak answers and two questions for the interviewer.'];
 let done=questions.filter((v,i)=>x['q'+i]).length;
 return `<form data-form="prep" data-id="${clean(id)}" class="stack pad"><div><div class="priorityHead"><h3>${clean(t)}</h3><span>${done} / ${questions.length}</span></div><div class="progress"><i style="width:${100*done/questions.length}%"></i></div></div>
 ${questions.map((v,i)=>`<label class="check"><input data-prep="${clean(id)}" type="checkbox" name="q${i}" ${x['q'+i]?'checked':''}>${clean(v)}</label>`).join('')}
 ${fld('official','Employer-confirmed process, source and deal notes',x.official,'area')}${fld('reported','Candidate reports and assumptions to verify',x.reported,'area')}${fld('answers','Answers & mock feedback',x.answers,'area')}<div><button class="primary">Save prep notes</button></div></form>`
}
function prep(){
 let list=jobs.filter(j=>app(j).saved||app(j).applied&&!closed(app(j).stage)||saved.prep['role:'+j.id]);
 return heading('Interview prep','Practise by discipline or open a specific role to save separate answers.')+`<div class="grid"><section class="panel">${section('Practice checklist')}${chips(Object.keys(topics),tab,'tab','tabs')}${prepare()}</section><aside class="panel">${section('Role-specific prep')}${list.map(j=>`<div class="line separate"><div>${btn('prepare',clean(j.company),j.id,'titleBtn')}<small>${clean(j.title)}</small></div>${btn('prepare',icon('right',16),j.id,'icon','Start prep')}</div>`).join('')||empty('No roles selected','Bookmark an opportunity or log an application to practise here.')}</aside></div>`
}
function settings(){
 let p=saved.profile,yn=[['','Unspecified'],'Yes','No'];
 return heading('Profile & data','Only enter details you want stored on this device.',btn('backup',icon('down',15)+' Back up or restore','','primary'))+`<div class="grid"><div class="stack"><section class="panel pad"><h2>Eligibility profile</h2><p class="space">These optional fields flag mismatches with recorded requirements. You control final eligibility after reviewing the official posting.</p>
 <form class="formgrid" data-form="profile">${fld('grad','Expected graduation',p.grad,'month')}${fld('degree','Enrolled degree',p.degree,[['','Unspecified'],'Undergraduate','Masters','MBA','Doctorate','Graduated'])}${fld('bachelorField','Bachelor’s degree discipline',p.bachelorField,[['','Unspecified'],'Business administration','Finance','Economics','Accounting','Real estate','Architecture','Engineering','Mathematics','Physics','Other'])}${fld('study','Year at programme start',p.study,[['','Unspecified'],'Penultimate','Final','Earlier','Graduated'])}${fld('years','Years of relevant experience',p.years,'number',false,'min="0" max="70" step="0.1"')}${fld('available','Available from',p.available,'date')}${fld('rights','UAE work authorisation',p.rights,yn)}${fld('national','UAE national',p.national,yn)}<div class="wide actions"><button class="primary">Save profile</button>${btn('clearProfile','Clear profile','','plain textlink')}</div></form></section>
 <section class="panel pad"><h2>CV matching</h2><p class="space" id="privateCvStatus"></p><textarea rows="6" id="privateCvText" aria-label="Private CV" placeholder="Paste CV text without contact details"></textarea><div class="actions space">${btn('cvSave','Save CV','','primary')}${btn('cvClear','Clear CV')}</div><p>Matching uses keywords from available descriptions. It cannot predict interview chances.</p></section></div>
 <aside class="stack"><section class="panel pad"><h2>Storage & privacy</h2><p class="space">Applications, CV text, contacts and notes are stored in this browser. Other people using this browser profile and pages on this same GitHub Pages origin may be able to read them. Clearing site data removes them.</p><p>Export an encrypted backup before changing devices. Keep your password separately. Employer icons may load from Google using public domains only.</p></section><section class="panel pad"><form data-form="notes" class="stack">${fld('notes','Private notes',saved.notes,'area',false,'rows="7"')}<button>Save notes</button></form></section></aside></div>`
}
function backup(){
 show('Backup & restore',`<p>Store applications, private profile, CV, contacts, prep and event progress in a password-protected file. The password cannot be recovered.</p>
 <form class="stack" data-form="export">${fld('password','Password (at least 10 characters)','','password',false,'required minlength="10" autocomplete="new-password"')}${fld('confirm','Repeat password','','password',false,'required autocomplete="new-password"')}<button class="primary">Download encrypted backup</button></form>
 <section><h3>Restore from a file</h3><p>Review the counts before importing. Existing entries take priority in a merge. Older Career Watch JSON files are also supported.</p></section><form class="stack" data-form="import">${fld('file','Backup','','file',false,'required accept=".json,.atlas"')}${fld('password','Password (blank for old JSON)','','password',false,'autocomplete="off"')}<button>Preview restore</button></form>`)
}
const encode64=bytes=>btoa(Array.from(new Uint8Array(bytes),x=>String.fromCharCode(x)).join(''));
const decode64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const encoder=new TextEncoder();
async function backupKey(password,salt){
 const base=await crypto.subtle.importKey('raw',encoder.encode(password),'PBKDF2',false,['deriveKey']);
 return crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt,iterations:600000},base,{name:'AES-GCM',length:256},false,['encrypt','decrypt'])
}
async function download(data){
 if(data.password!==data.confirm)return toast('Passwords do not match.',true);
 const salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12));
 let payload={state:saved,cv:localStorage.getItem(cvKey),events:read(eventsKey)};
 let sealed=await crypto.subtle.encrypt({name:'AES-GCM',iv},await backupKey(data.password,salt),encoder.encode(JSON.stringify(payload)));
 let file=JSON.stringify({format:'atlas-encrypted-v1',salt:encode64(salt),iv:encode64(iv),sealed:encode64(sealed)});
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([file],{type:'application/json'}));a.download='Career-Atlas-'+today()+'.atlas';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);hide();toast('Encrypted backup created.')
}
let pending=null;
function parseData(s){return JSON.parse(s,(k,v)=>['__proto__','constructor','prototype'].includes(k)?undefined:v)}
async function preview(data){
 if(data.file.size>10000000)throw Error();
 let r=parseData(await data.file.text());
 if(r.format==='atlas-encrypted-v1'){
  const payload=await crypto.subtle.decrypt({name:'AES-GCM',iv:decode64(r.iv)},await backupKey(data.password,decode64(r.salt)),decode64(r.sealed));r=parseData(new TextDecoder().decode(payload))
 }else if(r.format!=='career-watch-v1')throw Error();
 let s=r.state;
 if(!s?.entries||typeof s.entries!=='object'||Array.isArray(s.entries)||Object.values(s.entries).some(x=>!x||typeof x!=='object')||!Array.isArray(s.contacts||[]))throw Error();
 pending=r;
 show('Review backup',`<section>${dl('Applications',Object.values(s.entries).filter(x=>x.applied).length)}${dl('Contacts',(s.contacts||[]).length)}${dl('Saved CV',r.cv?'Yes':'No')}</section><p>Merge adds missing entries. Existing records, profile fields, CV and notes take priority on this device.</p>${btn('merge','Merge into this browser','','primary')}${btn('close','Cancel')}`)
}
function merge(){
 if(!pending)return;
 let s=pending.state;
 let result={...s,...saved};
 for(let field of ['entries','custom','profile','prep'])result[field]={...s[field],...saved[field]};
 result.contacts=[...saved.contacts,...(s.contacts||[]).filter(c=>!saved.contacts.some(x=>x.id===c.id))];result.notes=saved.notes||s.notes||'';
 if(pending.cv&&!localStorage.getItem(cvKey))localStorage.setItem(cvKey,pending.cv);
 if(pending.events)localStorage.setItem(eventsKey,JSON.stringify({...pending.events,...read(eventsKey)}));
 localStorage.setItem(dataKey,JSON.stringify(result));location.reload()
}


const pages={dashboard:['Today',dashboard,'For you'],openings:['Opportunities',openings,'For you'],applications:['Applications',applications,'All'],companies:['Companies',directory,'All firms'],network:['Networking',contacts,''],prep:['Prep',prep,'Banking'],notes:['Profile',settings,'']};
function render(){
 const nav=$('nav');
 let pos=nav.scrollLeft;
 nav.innerHTML=Object.keys(pages).filter(k=>k!=='notes').map(k=>`<a href="#${k}" ${page===k?'class="active" aria-current="page"':''}>${pages[k][0]}</a>`).join('')+'<a href="events.html">Programmes</a>';
 nav.scrollLeft=pos;
 $('settings').classList.toggle('active',page==='notes');
 root.innerHTML=pages[page][1]();
 if(page==='notes'){try{$('privateCvText').value=localStorage.getItem(cvKey)||''}catch{}CareerCV.status()}
 $('refresh').innerHTML=icon('pulse',16)+' Last scan '+when(meta.lastAttemptAt,true)+' · '+(meta.lastAttemptAt?new Date(meta.lastAttemptAt).toLocaleTimeString('en-GB',{timeZone:'Asia/Dubai',hour:'2-digit',minute:'2-digit'})+' GST':'')+' · Coverage';
 for(let el of root.querySelectorAll('.tabs .selected,.chips .selected'))if(el.offsetLeft>el.parentElement.clientWidth-75)el.parentElement.scrollLeft=el.offsetLeft-90
}
function route(to,sectionName='',preset={}){
 if(drawer.open)hide();
 to=({jobs:'openings',roles:'openings',watchlist:'companies',firms:'companies',cvPrivate:'notes',myApplications:'applications'})[to]||to;
 if(!Object.hasOwn(pages,to))to='dashboard';
 page=to;filters=preset;q='';limit=40;tab=sectionName||pages[page][2];render();window.scrollTo(0,0);
 const a=$('nav').querySelector('.active');if(a)$('nav').scrollLeft=a.offsetLeft-90
}
function go(to,sectionName='',preset={}){
 if(location.hash!=='#'+to)history.pushState(null,'','#'+to);
 route(to,sectionName,preset)
}
function searchResults(v){
 const has=s=>s.toLowerCase().includes(v.toLowerCase().trim());
 return [...jobs.filter(j=>(current(j)&&!isOnly(j)||app(j).saved||app(j).applied)&&has(j.company+' '+j.title)).sort(rank).slice(0,9).map(j=>btn('role',clean(j.company)+' · '+clean(j.title)+icon('right',14),j.id,'plain line')),...companies.filter(c=>has(c.name)).slice(0,7).map(c=>btn('firm',clean(c.name)+tag('Employer'),c.id,'plain line'))].join('')||empty('No matches')
}
function findAll(){show('Search',`${search('Search roles and employers','','globalFind')}<div id="results">${searchResults('')}</div>`);$('globalFind').focus()}
function commit(msg='Saved on this browser.'){
 build();if(drawer.open)hide();render();if($('storageWarning').hidden)toast(msg)
}
document.addEventListener('click',ev=>{
 const a=ev.target.closest('[data-act]');if(!a)return;
 const {act,id=''}=a.dataset,j=byId(id),c=firmById(id);
 switch(act){
 case 'close':hide();break;
 case 'go':if(id==='Agenda')show('Calendar',timeline(tasks()));else if(['Active','Interviews','Assessments','Offers'].includes(id))go('applications',id);else go('openings',id);break;
 case 'tab':tab=id;if(page==='openings'){delete filters.scope;delete filters.order}limit=40;render();break;
 case 'reset':route(page);break;
 case 'more':limit+=50;render();break;
 case 'agenda':show('Calendar',timeline(tasks()));break;
 case 'health':healthPanel();break;
 case 'tier':filters.tier=filters.tier===id?'':id;render();break;
 case 'expandTiers':if(expandedTiers.size===4)expandedTiers.clear();else tiers.forEach(t=>expandedTiers.add(t.id));render();break;
 case 'stale':go('companies','Overdue',{tier:'1'});break;
 case 'coverage':go('companies','All firms',{coverage:id});break;
 case 'search':findAll();break;
 case 'role':role(j);break;
 case 'save':edit(key(j)).saved=!app(j).saved;if(drawer.open){build();role(j);render()}else commit(app(j).saved?'Role saved.':'Bookmark removed.');break;
 case 'dismiss':edit(key(j)).hidden=!app(j).hidden;commit();break;
 case 'firm':company(c);break;
 case 'star':edit(fkey(c)).saved=!state(fkey(c)).saved;persist();render();if(drawer.open)company(c);break;
 case 'add':editApp(null);break;
 case 'edit':editApp(j);break;
 case 'application':if(j&&app(j).applied){go('applications','All');editApp(j)}break;
 case 'unlog':if(confirm('Remove this application from the tracker? Its notes will remain in saved roles.')){Object.assign(edit(key(j)),{applied:false,saved:true});commit('Moved to saved roles.')}break;
 case 'contact':contact(id);break;
 case 'contactFor':contact('',id);break;
 case 'removeContact':if(confirm('Delete this contact?')){saved.contacts=saved.contacts.filter(x=>x.id!==id);commit('Contact deleted.')}break;
 case 'prepare':show(j.company+' · Interview prep',identity(j)+prepare(j));break;
 case 'backup':backup();break;
 case 'merge':try{merge()}catch{toast('Could not restore. Check storage space.',true)}break;
 case 'clearProfile':if(confirm('Clear the eligibility profile?')){saved.profile={};saved.profileVersion=Date.now();commit('Profile cleared.')}break;
 case 'cvSave':CareerCV.save();break;
 case 'cvClear':if(confirm('Remove the CV from this browser?'))CareerCV.clear();break;
 }
});
document.addEventListener('input',e=>{
 const t=e.target;
 if(t.id==='find'){let pos=t.selectionStart;if(page==='openings')filters.moreOpen=!!$('extraFilters')?.open;q=t.value;limit=40;render();$('find').focus({preventScroll:true});$('find').setSelectionRange(pos,pos)}
 if(t.id==='globalFind')$('results').innerHTML=searchResults(t.value)
});
document.addEventListener('change',e=>{
 const el=e.target,d=el.dataset;
 if(d.changeTier){const c=firmById(d.changeTier);edit(fkey(c)).tier=el.value;if(persist()){const n=firmClass(c)[1];expandedTiers.add(n);if(filters.tier)filters.tier=String(n);render();toast('Saved in Tier '+n+'.')}}
 if(d.filter){if(page==='openings'){filters.moreOpen=!!$('extraFilters')?.open;if(d.filter==='scope')delete filters.order}filters[d.filter]=el.value;limit=40;render()}
 if(d.stage){const x=edit('job:'+d.stage);setStage(x,el.value);commit('Stage updated.')}
 if(d.prep){
 const f=el.form,x=saved.prep[d.prep]||={};x[el.name]=el.checked;persist();
 let n=f.querySelectorAll('input:checked').length,total=f.querySelectorAll('input').length;
 f.querySelector('.priorityHead span').textContent=n+' / '+total;f.querySelector('.progress i').style.width=100*n/total+'%'
 }
});
document.addEventListener('submit',async e=>{
 const f=e.target;if(!f.dataset.form)return;e.preventDefault();
 const data=Object.fromEntries(new FormData(f));let {id='',form}=f.dataset;
 for(let k in data)if(typeof data[k]==='string')data[k]=data[k].trim();
 if(form==='export'||form==='import'){
   const b=f.querySelector('button');b.disabled=true;
   try{if(form==='export')await download(data);else await preview(data)}catch{toast(form==='export'?'Backup could not be created. Check secure browser storage.':'Check your file and password. No records were changed.',true)}finally{b.disabled=false}return
 }
 if(form==='application'){
  let {company,title,url,location:city,stage,...values}=data;
  if(values.start&&values.end&&values.start>values.end)return toast('End must follow the start.',true);
  if(company!==undefined){
   if(!company||!title)return toast('Enter the employer and role.',true);
   if(url&&!safe(url))return toast('Use a direct HTTPS employer link.',true);
   if(!id){
    let existing=jobs.find(j=>url&&j.url===url||j.company.toLowerCase()===company.toLowerCase()&&j.title.toLowerCase()===title.toLowerCase());
    if(existing&&app(existing).applied)return toast('Already tracked. Edit the existing entry.',true);
    id=existing?.id||'local-'+uid()
   }
   if(!byId(id)||byId(id).local)saved.custom[id]={id,company,title,url,location:city}
  }
  let x=edit('job:'+id);setStage(x,stage);Object.assign(x,values,{applied:true});
 }else if(form==='decision'){
  if(data.decision==='Eligible'&&(evaluate(byId(id)).block.length||archived(byId(id))))return toast('Resolve the eligibility conflict or archived listing first.',true);
  Object.assign(edit('job:'+id),data,{checked:today(),reviewVersion:saved.profileVersion||0})
 }else if(form==='company')Object.assign(edit('firm:'+id),data);
 else if(form==='contact'){
  if(!data.name)return toast('Enter a name.',true);
  const c={...data,id:id||uid()};if(id)saved.contacts=saved.contacts.map(x=>x.id===id?c:x);else saved.contacts.push(c)
 }else if(form==='profile'){saved.profile=data;saved.profileVersion=Date.now()}
 else if(form==='notes')saved.notes=data.notes;
 else if(form==='prep')saved.prep[id]=data;
 commit()
});
document.addEventListener('keydown',e=>{if(e.key==='/'&&!drawer.open&&!e.target.closest('input,textarea,select')){e.preventDefault();findAll()}});
drawer.addEventListener('close',()=>{if(!drawer.open){if($('feedback'))document.body.append($('feedback'));drawer.replaceChildren();pending=null}});
window.addEventListener('hashchange',()=>route(location.hash.slice(1)));
window.addEventListener('storage',e=>{if(e.key===dataKey&&e.newValue!==JSON.stringify(saved)){storageOK=false;$('storageWarning').hidden=false;$('storageWarning').textContent='Data changed in another tab. Reload before making any further edits.'}});
$('settings').innerHTML=icon('sliders',19);document.querySelector('[data-act="search"]').innerHTML=icon('search',19);
build();route(location.hash.slice(1)||(location.pathname?.endsWith('/companies.html')?'companies':'dashboard'));

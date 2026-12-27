#!/usr/bin/env python3
"""Refresh supported employer-published recruiting feeds into data/jobs.json.

No credentials. Never guesses deadlines or declares jobs closed just because a site failed.
Run: python scripts/update_jobs.py
"""
from __future__ import annotations
import hashlib
import official_boards
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import unquote
from datetime import datetime, timezone, date
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlparse, urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/jobs.json'
SOURCES = ROOT / 'config/sources.json'
NOW = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')
TODAY = NOW[:10]
HOST_COOLDOWNS = {}
HOST_LAST_REQUEST = {}
WORKDAY_THROTTLED_HOSTS = set()
WORKDAY_COOLDOWN_UNTIL = 0.0
DETAIL_MAX_AGE = 48 * 3600

class DeferredFeed(OSError):
    pass

def active_cooldown(host):
    return max(HOST_COOLDOWNS.get(host,0), WORKDAY_COOLDOWN_UNTIL if 'myworkdayjobs.com' in host else 0)

def retry_after_seconds(header, now):
    try: return max(0,int(header))
    except (ValueError,TypeError):
        try: return max(0,parsedate_to_datetime(header).timestamp()-now)
        except (ValueError,TypeError,OverflowError): return 0

def note_throttle(host, header=None):
    global WORKDAY_COOLDOWN_UNTIL
    now=time.time()
    until=now+max(6*3600,retry_after_seconds(header,now))
    HOST_COOLDOWNS[host]=max(HOST_COOLDOWNS.get(host,0),until)
    if 'myworkdayjobs.com' in host:
        WORKDAY_THROTTLED_HOSTS.add(host)
        if len(WORKDAY_THROTTLED_HOSTS)>=3:
            WORKDAY_COOLDOWN_UNTIL=max(WORKDAY_COOLDOWN_UNTIL,now+6*3600)

def iso_timestamp(v):
    try: return datetime.fromisoformat(str(v).replace('Z','+00:00')).timestamp()
    except (TypeError,ValueError,OverflowError): return 0

def should_fetch_details(old):
    return not old.get('description') or time.time()-iso_timestamp(old.get('detailsCheckedAt'))>=DETAIL_MAX_AGE

def selected_feeds(feeds, mode='all'):
    if mode=='all': return feeds
    priority=[f for f in feeds if f.get('priority')=='high']
    normal=[f for f in feeds if f.get('priority')!='high']
    if mode.startswith('slot') and mode[-1:] in ('0','1','2','3'):
        return priority+normal[int(mode[-1])::4]
    if mode=='priority': return priority
    if mode=='fast': return [f for f in feeds if f.get('fast_priority') and f.get('provider') in ('greenhouse','smartrecruiters','ashby','official_board')]
    raise ValueError('Unknown scan mode: '+mode)


def source_key(source):
    return '|'.join([source['company'],source['provider'],source.get('host',''),source['board']])

def legacy_source_key(job, feeds):
    """Assign old IDs to a known board without guessing for multi-board employers."""
    candidates=[f for f in feeds if f['company']==job.get('company') and f['provider']==job.get('source')]
    if job.get('source')=='workday':
        u=urlparse(job.get('url',''))
        parts=[unquote(p) for p in u.path.split('/') if p]
        candidates=[f for f in candidates if u.netloc.lower()==f.get('host','').lower() and f.get('site') in parts]
    return source_key(candidates[0]) if len(candidates)==1 else ''

def request_json(req, timeout, retries=1):
    """Pace requests by host; never retry 429 within a scan or evade restrictions."""
    host=urlparse(req.full_url).hostname or ''
    if active_cooldown(host)>time.time():
        raise DeferredFeed('Rate-limit cooldown active; request not sent')
    for attempt in range(retries+1):
        pause=max(0,1.0-(time.monotonic()-HOST_LAST_REQUEST.get(host,0)))
        if pause:time.sleep(pause)
        HOST_LAST_REQUEST[host]=time.monotonic()
        try:
            with urlopen(req,timeout=timeout) as res:
                return json.load(res)
        except HTTPError as exc:
            header=exc.headers.get('Retry-After') if exc.headers else None
            if exc.code==429:
                note_throttle(host,header)
                raise
            if exc.code not in (502,503,504) or attempt==retries:raise
            delay=max(4,retry_after_seconds(header,time.time()))
            if delay>30:raise
            time.sleep(delay)

def fetch_json(url: str):
    req = Request(url, headers={'User-Agent':'CareerWatchJobMonitor/1.0 (+github-pages; public official posting API)', 'Accept':'application/json'})
    return request_json(req,25)

def relevant(job, cfg):
    place = ' '.join([str(job.get('location') or '')] + [str(x.get('location') or '') for x in job.get('secondaryLocations') or []])
    postal = (job.get('address') or {}).get('postalAddress') or {}
    place += ' ' + ' '.join(str(postal.get(k) or '') for k in ('addressLocality','addressRegion','addressCountry'))
    if not any(k.lower() in place.lower() for k in cfg['location_keywords']):
        return False
    title = str(job.get('title') or '')
    # Some banks retain nationality-restricted and past-intake postings in
    # public feeds. These are not actionable for this user's shortlist.
    if re.search(r'\b(?:uae\s+)?nationals?\s+only\b|\bemiratis?\s+only\b|emiratization|emiratisation',title,re.I):
        return False
    intake_years=[int(y) for y in re.findall(r'\b(20\d{2})\b',title)]
    if intake_years and max(intake_years)<int(TODAY[:4]):
        return False
    if re.search(cfg.get('exclude_title_regex', r'(?!)'), title):
        # Do not remove capital-markets sales/trading or asset-management sales internships.
        # Broad sales and business-development roles remain excluded.
        if not re.search(cfg.get('include_finance_sales_title_regex', r'(?!)'), title):
            return False
    if re.search(cfg.get('exclude_senior_title_regex', r'(?!)'),title):
        return False
    text = title+' '+str(job.get('department') or '')
    return bool(re.search(cfg['include_title_regex'], text))

def flags_from_title(title, location='', description=''):
    """Conservative flags: signals to verify, never definitive eligibility claims."""
    t=title.lower()
    flags=[]
    if re.search(r'\b(mba|master of business administration)\b', t):flags.append('MBA programme – check eligibility')
    if re.search(r'\b(summer|spring|off.cycle|intern|graduate|campus)\b', t):flags.append('Student or graduation rules – check eligibility')
    if re.search(r'\b(director|principal|vp|vice president|senior|lead)\b', t):flags.append('Senior role – check years required')
    if re.search(r'\b(quant|quantitative|trader|systematic)\b', t):flags.append('Quantitative skills may be required')
    if re.search(r'uae nationals? only|emiratis? only|emiratization|emiratisation', t):flags.append('UAE nationality required – ineligible without UAE citizenship')
    elif re.search(r'uae nationals? preferred|emiratis? preferred',t):flags.append('UAE nationals preferred – check whether other applicants are accepted')
    if description:
        body=re.sub(r'<[^>]*>',' ',description).lower()
        if re.search(r'\b(?:uae|emirati) nationals?\s+only\b|\bonly\s+(?:for\s+)?(?:uae|emirati) nationals?\b',body):
            flags.append('UAE nationality required – ineligible without UAE citizenship')
        if re.search(r'\bpenultimate[ -]year\b',body):
            flags.append('Penultimate-year student requirement – verify degree eligibility')
        if re.search(r'\bfinal[ -]year\b',body):
            flags.append('Final-year requirement – verify graduation date')
    return list(dict.fromkeys(flags))

def programme_from_title(title, label=''):
    t=(title+' '+label).lower()
    if 'summer' in t and ('intern' in t or 'analyst' in t):return 'Summer internship'
    if 'spring' in t and ('intern' in t or 'analyst' in t):return 'Spring internship'
    if 'off-cycle' in t or 'off cycle' in t:return 'Off-cycle internship'
    if 'intern' in t:return 'Internship'
    if 'graduate' in t or 'campus' in t or ('rotational' in t and 'analyst' in t):return 'Graduate / full-time'
    return 'Full-time / other'

def normalize(job, company):
    url = job.get('jobUrl') or job.get('applyUrl') or ''
    if not url.startswith('https://jobs.ashbyhq.com/'):
        return None
    label = job.get('employmentType') or 'Role'
    title = str(job.get('title') or '').strip()
    if not title: return None
    loc = job.get('location') or ''
    secondary = [x.get('location','') for x in job.get('secondaryLocations') or []]
    location = ', '.join(x for x in [loc] + secondary if x)
    published = str(job.get('publishedAt') or '')[:10]
    return {'id':'ashby-'+hashlib.sha256(url.split('?')[0].encode('utf8')).hexdigest()[:18],
      'company':company, 'title':title, 'url':url, 'location':location,
      'programme': programme_from_title(title,label), 'eligibilityFlags':flags_from_title(title),
      'deadline':'', 'publishedAt':published, 'source':'ashby',
      'sourceBoard':company, 'status':'active', 'description':str(job.get('descriptionPlain') or '')[:12000], 'guidance':cv_guidance(title,str(job.get('descriptionPlain') or '')),
      'note':'From employer-published Ashby feed. Confirm eligibility, location and deadline on the posting.'}

def cv_guidance(title, description=''):
    text=(title+' '+description).lower()
    show=[]; work=[]
    if re.search(r'credit|bank|lending|treasury|working capital',text):
        show.append('Quantify financing transactions and credit assessment experience.')
        work.append('Review credit ratios, cash-flow analysis and financing structures.')
    if re.search(r'consult|strategy|market entry|transformation|advisory',text):
        show.append('Show client-facing projects and structured commercial problem solving.')
        work.append('Practice profitability, market sizing and market entry cases.')
    if re.search(r'investment|valuation|transaction|m&a|deal|financial model',text):
        show.append('Highlight financial analysis, valuation projects and transaction exposure.')
        work.append('Practice three-statement models, DCF and comparable valuations.')
    return {'showcase':show or ['Quantified achievements and analytical projects.'],
            'workOn':work or ['Review employer requirements and prepare relevant examples.'],
            'method':'Keyword matching, not AI assessment'}

def greenhouse_normalize(job, company):
    """Normalize Greenhouse's public Job Board API; never infer a closing date."""
    url = str(job.get('absolute_url') or '')
    if not url.startswith('https://'): return None
    title = str(job.get('title') or '').strip()
    if not title: return None
    loc = job.get('location') or {}
    location = loc.get('name','') if isinstance(loc,dict) else str(loc)
    updated = str(job.get('updated_at') or '')[:10]
    return {'id':'greenhouse-'+hashlib.sha256(url.split('?')[0].encode('utf8')).hexdigest()[:18],
      'company':company,'title':title,'url':url,'location':location,
      'programme':programme_from_title(title), 'eligibilityFlags':flags_from_title(title),
      'deadline':'','publishedAt':'','updatedAt':updated,'source':'greenhouse',
      'sourceBoard':company,'status':'active', 'description':re.sub(r'<[^>]*>',' ',str(job.get('content') or ''))[:12000], 'guidance':cv_guidance(title,str(job.get('content') or '')),
      'note':'Employer-published Greenhouse posting; API updated_at is not necessarily the original posting date. Check requirements and deadline on the employer page.'}

def fetch_workday(source, page_fetcher=None):
    """Fetch Workday postings, falling back to an explicitly PARTIAL UAE search.

    A large worldwide board or a broken global pagination must never be labelled
    a verified complete feed. Location-query coverage is useful, not exhaustive.
    """
    host=source['host']
    tenant=source['tenant']
    site=source['site']
    base='https://'+host+'/wday/cxs/'+quote(tenant,safe='')+'/'+quote(site,safe='')
    def request_page(term, offset):
        if page_fetcher is not None:
            return page_fetcher(term,offset)
        payload=json.dumps({'appliedFacets':{},'limit':20,'offset':offset,'searchText':term}).encode('utf-8')
        req=Request(base+'/jobs',data=payload,headers={'User-Agent':'Mozilla/5.0 CareerAtlas/1.0','Accept':'application/json','Content-Type':'application/json'},method='POST')
        return request_json(req,30)

    def page_through(term):
        result=[];offset=0;total=None
        while total is None or offset<total:
            doc=request_page(term,offset)
            batch=doc.get('jobPostings')
            if not isinstance(batch,list): raise ValueError('Workday returned no jobPostings array')
            if total is None: total=int(doc.get('total',len(batch)))
            if total>1200: raise ValueError('Workday query exceeds 1200-posting limit')
            if not batch and offset<total: raise ValueError('Workday pagination incomplete')
            result.extend(batch)
            offset+=len(batch)
            if not batch:break
        return result

    if source.get('prefer_geographic'):
        scoped={};successful=0;errors=[]
        for term in ('Dubai','Abu Dhabi','United Arab Emirates','UAE'):
            try:
                for job in page_through(term):
                    key=job.get('externalPath') or (job.get('title',''),job.get('locationsText',''))
                    scoped[str(key)]=job
                successful+=1
            except (ValueError,OSError) as exc:
                errors.append(str(exc)[:90])
                if isinstance(exc,DeferredFeed) or isinstance(exc,HTTPError) and exc.code==429:break
        if not successful:raise OSError('UAE search unavailable: '+'; '.join(errors))
        return list(scoped.values()),base,'partial'

    try:
        return page_through(''),base,'complete'
    except (ValueError, OSError) as original_error:
        if isinstance(original_error,HTTPError) and original_error.code==429: raise
        # Workday's public CXS search can return a smaller geography-relevant
        # subset even for worldwide boards with many thousands of jobs.
        # These keyword searches cannot guarantee every UAE listing is found.
        scoped={};successful=0;errors=[]
        for term in ('Dubai','Abu Dhabi','United Arab Emirates','UAE'):
            try:
                for job in page_through(term):
                    key=job.get('externalPath') or (job.get('title',''),job.get('locationsText',''))
                    scoped[str(key)]=job
                successful+=1
            except (ValueError,OSError) as exc:
                if isinstance(exc,HTTPError) and exc.code==429: raise
                errors.append(f'{term}: {str(exc)[:75]}')
        if successful!=4:
            raise ValueError('Global Workday scan failed; UAE fallback incomplete: '+', '.join(errors)) from original_error
        return list(scoped.values()),base,'partial'

def workday_details(base,external):
    """Fetch description for a shortlisted job, without blocking listing discovery."""
    if not external.startswith('/'):return {}
    try:
        req=Request(base+external,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
        doc=request_json(req,12,retries=0)
        return doc.get('jobPostingInfo') or {}
    except Exception:return {}

def fetch_smartrecruiters(board):
    """Read all public company postings; refuse incomplete boards."""
    results=[];offset=0;total=None
    while total is None or offset<total:
        doc=fetch_json('https://api.smartrecruiters.com/v1/companies/'+quote(board,safe='')+'/postings?limit=100&offset='+str(offset))
        batch=doc.get('content')
        if not isinstance(batch,list):raise ValueError('SmartRecruiters response missing content array')
        if total is None:total=int(doc.get('totalFound',len(batch)))
        if total>1200:raise ValueError('SmartRecruiters board exceeds full-scan limit')
        if not batch and offset<total:raise ValueError('SmartRecruiters pagination incomplete')
        results.extend(batch);offset+=len(batch)
        if not batch:break
    return results

def smartrecruiters_normalize(raw,company,board):
    title=str(raw.get('name') or '').strip()
    ident=str(raw.get('id') or '')
    if not title or not ident:return None
    loc=raw.get('location') or {}
    location=', '.join(str(loc.get(k) or '') for k in ('city','region','country') if loc.get(k))
    url='https://jobs.smartrecruiters.com/'+quote(board,safe='')+'/'+quote(ident,safe='')
    return {'id':'smartrecruiters-'+hashlib.sha256((company+ident).encode()).hexdigest()[:18],
            'company':company,'title':title,'url':url,'location':location,
            'programme':programme_from_title(title),'eligibilityFlags':flags_from_title(title),
            'deadline':'','publishedAt':str(raw.get('releasedDate') or '')[:10],
            'source':'smartrecruiters','sourceBoard':company,'status':'active',
            'guidance':cv_guidance(title),
            'note':'Public SmartRecruiters employer posting; confirm eligibility and deadline.'}

def smartrecruiters_details(board,ident):
    try:
        doc=fetch_json('https://api.smartrecruiters.com/v1/companies/'+quote(board,safe='')+'/postings/'+quote(str(ident),safe=''))
        sections=(doc.get('jobAd') or {}).get('sections') or {}
        description=' '.join(str(v.get('text') if isinstance(v,dict) else v or '') for v in sections.values())
        return {'description':re.sub(r'<[^>]*>',' ',description)[:12000],
                'url':doc.get('postingUrl') or doc.get('applyUrl') or ''}
    except Exception:return {}

def oracle_requisitions(source, fetcher=fetch_json):
    """Public Oracle Candidate Experience UAE keyword searches; partial coverage only."""
    base='https://'+source['host']+'/hcmRestApi/resources/latest/recruitingCEJobRequisitions'
    found={};successful=0;errors=[]
    for term in ('Dubai','Abu Dhabi','United Arab Emirates'):
        try:
            offset=0
            while True:
                finder='findReqs;siteNumber='+source['site']+',keyword="'+term+'",limit=50,offset='+str(offset)+',sortBy=POSTING_DATES_DESC'
                params=urlencode({'onlyData':'true','expand':'requisitionList.secondaryLocations','finder':finder})
                doc=fetcher(base+'?'+params)
                blocks=doc.get('items')
                if not isinstance(blocks,list) or not blocks or not isinstance(blocks[0].get('requisitionList'),list):
                    raise ValueError('Oracle response lacks requisitionList')
                block=blocks[0];batch=block['requisitionList']
                total=int(block['TotalJobsCount'])
                if total>500:raise ValueError('Oracle keyword result exceeds 500-posting budget')
                for raw in batch:
                    if raw.get('Id') is not None:found[str(raw['Id'])]=raw
                if not batch and offset<total:raise ValueError('Incomplete Oracle pagination')
                offset+=len(batch)
                if offset>=total or not batch:break
            successful+=1
        except (OSError,ValueError,KeyError,TypeError) as exc:
            errors.append(str(exc)[:120])
            if isinstance(exc,DeferredFeed) or isinstance(exc,HTTPError) and exc.code==429:break
    if not successful:raise OSError('Oracle UAE search unavailable: '+'; '.join(errors))
    return list(found.values()),errors

def oracle_locations(raw):
    locations=[str(raw.get('PrimaryLocation') or '')]
    secondary=raw.get('secondaryLocations') or []
    if isinstance(secondary,dict):secondary=secondary.get('items',[])
    for r in secondary:
        if isinstance(r,dict):
            locations.append(str(r.get('LocationName') or r.get('Location') or r.get('Name') or ''))
    return ', '.join(dict.fromkeys(x for x in locations if x))

def oracle_details(source, ident):
    base='https://'+source['host']+'/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails'
    params=urlencode({'onlyData':'true','expand':'all','finder':'ById;Id="'+ident+'",siteNumber='+source['site']})
    try:
        data=fetch_json(base+'?'+params).get('items') or []
        return data[0] if data else {}
    except (OSError,ValueError,TypeError,KeyError):return {}

def oracle_id_from_url(url):
    parsed=urlparse(str(url))
    m=re.search(r'/job/(\d+)(?:/|$)',parsed.path)
    return (parsed.hostname,m.group(1)) if m else None

def exact_iso_day(*values):
    for value in values:
        raw=str(value or '')
        if not re.match(r'^\d{4}-\d{2}-\d{2}(?:$|T)',raw):continue
        try:return date.fromisoformat(raw[:10]).isoformat()
        except ValueError:pass
    return ''

def exact_posting_date(*values):
    """Accept only explicit absolute dates, never relative labels or discovery dates."""
    for value in values:
        raw = str(value or '')
        if not re.match(r'^\d{4}-\d{2}-\d{2}(?:$|T)', raw):
            continue
        try:
            day = date.fromisoformat(raw[:10])
            if day.isoformat() <= TODAY:
                return day.isoformat()
        except ValueError:
            pass
    return ''

def workday_normalize(raw,company,base):
    title=str(raw.get('title') or '').strip()
    location=str(raw.get('locationsText') or '')
    external=str(raw.get('externalPath') or '')
    if not title or not external.startswith('/'): return None
    url=base.rsplit('/wday/cxs/',1)[0]+'/en-US/'+quote(base.rsplit('/',1)[-1],safe='')+external
    return {'id':'workday-'+hashlib.sha256((company+external).encode()).hexdigest()[:18],
            'company':company,'title':title,'url':url,'location':location,
            'programme':programme_from_title(title),'eligibilityFlags':flags_from_title(title),
            'deadline':'','publishedAt':exact_posting_date(raw.get('postedOn'),raw.get('datePosted'),raw.get('publishedAt')),'source':'workday','sourceBoard':company,
            'status':'active','guidance':cv_guidance(title),
            'note':'Employer Workday listing; confirm location, eligibility and deadline on the official posting.'}

def update(path=DATA, config_path=SOURCES, fetcher=fetch_json, scan_mode='all'):
    global WORKDAY_COOLDOWN_UNTIL
    HOST_COOLDOWNS.clear();HOST_LAST_REQUEST.clear();WORKDAY_THROTTLED_HOSTS.clear();WORKDAY_COOLDOWN_UNTIL=0.0
    cfg = json.loads(config_path.read_text())
    doc = json.loads(path.read_text())
    existing = {x['id']:x for x in doc.get('jobs',[]) if x.get('id')}
    for old in existing.values():
        if not old.get('sourceKey'):
            old['sourceKey']=legacy_source_key(old,cfg['feeds'])
    previous=doc.get('meta') or {}
    for host,until in (previous.get('hostCooldowns') or {}).items():
        if isinstance(until,(int,float)) and until>time.time():HOST_COOLDOWNS[host]=until
    WORKDAY_COOLDOWN_UNTIL=float(previous.get('workdayCooldownUntil') or 0)
    previous_health={r.get('sourceKey'):r for r in previous.get('sources',[]) if r.get('sourceKey')}
    outcomes=[]; num_added=0; num_changed=0; changed_ids=[]
    selected=selected_feeds(cfg['feeds'],scan_mode)
    # Fair scheduling after service-wide cooldowns. Give the least recently
    # attempted Workday boards a turn before repeating earlier requests.
    wd=[f for f in selected if f['provider']=='workday']
    wd.sort(key=lambda f:previous_health.get(source_key(f),{}).get('checkedAt') or '')
    selected=[f for f in selected if f['provider']!='workday']+wd
    for source in selected:
        board, company = source['board'], source['company']
        provider=source['provider']
        source_cfg={**cfg,'include_title_regex':cfg['role_first_title_regex']} if company in cfg.get('role_first_companies',[]) and cfg.get('role_first_title_regex') else cfg
        key_for_board=source_key(source)
        host=source.get('host','')
        if host and active_cooldown(host)>time.time():
            old_health=previous_health.get(key_for_board,{})
            outcomes.append({**old_health,'company':company,'board':board,'sourceKey':key_for_board,'provider':provider,'status':'deferred','count':None,'lastAttemptAt':NOW,'error':'Rate-limit cooldown active; no new request sent','nextEligibleAt':datetime.fromtimestamp(active_cooldown(host),timezone.utc).isoformat()})
            continue
        if provider=='official_board':
            try:
                pause=1.5-(time.monotonic()-HOST_LAST_REQUEST.get(host,0))
                if pause>0:time.sleep(pause)
                HOST_LAST_REQUEST[host]=time.monotonic()
                rows=official_boards.collect(source,lambda title,loc:relevant({'title':title,'location':loc},source_cfg))
                new,changed=official_boards.merge(rows,source,existing,NOW,key_for_board,flags_from_title,programme_from_title)
                num_added+=len(new); num_changed+=len(changed); changed_ids+=changed
                outcomes.append(dict(company=company,board=board,sourceKey=key_for_board,provider=provider,status='partial',count=len(rows),checkedAt=NOW,warning='Public listing page only. Additional pages may exist.'))
            except Exception as exc:
                if isinstance(exc,HTTPError) and exc.code==429:note_throttle(host,exc.headers.get('Retry-After') if exc.headers else None)
                outcomes.append(dict(company=company,board=board,sourceKey=key_for_board,provider=provider,status='failed',count=None,checkedAt=NOW,error=str(exc)[:150]))
            continue
        if provider=='oracle':
            try:
                records,warnings=oracle_requisitions(source,fetcher)
                count=0
                for raw in records:
                    title=str(raw.get('Title') or '').strip()
                    loc=oracle_locations(raw)
                    ident=str(raw.get('Id') or '')
                    if not ident.isdigit() or not title or not relevant({'title':title,'location':loc},source_cfg):continue
                    count+=1
                    url='https://'+host+'/hcmUI/CandidateExperience/en/sites/'+source['site']+'/job/'+ident
                    canonical=(host,ident)
                    seed=next((j for j in existing.values() if j.get('company')==company and oracle_id_from_url(j.get('url',''))==canonical),None)
                    ident_key=seed['id'] if seed else 'oracle-'+hashlib.sha256((company+'|'+host+'|'+ident).encode()).hexdigest()[:18]
                    old=existing.get(ident_key,{})
                    detail=oracle_details(source,ident) if should_fetch_details(old) else {}
                    description=' '.join(str(detail.get(k) or '') for k in ('ExternalDescriptionStr','ExternalQualificationsStr','ExternalResponsibilitiesStr'))
                    description=re.sub(r'<[^>]*>',' ',description).strip()[:12000] or old.get('description','') or re.sub(r'<[^>]*>',' ',str(raw.get('ShortDescriptionStr') or ''))[:12000]
                    published=exact_posting_date(detail.get('ExternalPostedStartDate'),raw.get('PostedDate'))
                    deadline=exact_iso_day(detail.get('ApplicationDeadline'),detail.get('ExternalPostedEndDate'),raw.get('ApplicationDeadline'))
                    flags=list(dict.fromkeys(flags_from_title(title,loc,description)+old.get('eligibilityFlags',[])))
                    item={**old,'id':ident_key,'company':company,'title':title,'location':loc,'url':url,
                          'source':'oracle','sourceBoard':company,'sourceKey':key_for_board,'status':'active',
                          'programme':programme_from_title(title),'eligibilityFlags':flags,
                          'description':description,'guidance':cv_guidance(title,description),
                          'firstSeen':old.get('firstSeen',TODAY),'firstSeenAt':old.get('firstSeenAt') or old.get('firstSeen',NOW),
                          'lastSeen':TODAY,'lastSeenAt':NOW,'detailsCheckedAt':NOW if detail else old.get('detailsCheckedAt',''),
                          'publishedAt':published or old.get('publishedAt',''),'deadline':deadline or old.get('deadline',''),
                          'publicationDateSource':'Employer Oracle posting date' if published else old.get('publicationDateSource',''),
                          'publicationDateSourceUrl':url if published else old.get('publicationDateSourceUrl',''),
                          'deadlineSource':'Employer Oracle structured deadline' if deadline else old.get('deadlineSource',''),
                          'deadlineVerifiedAt':TODAY if deadline else old.get('deadlineVerifiedAt',''),
                          'note':'Official Oracle Candidate Experience posting; UAE keyword scan is partial. Check full eligibility and live status.'}
                    if old and deadline and deadline!=old.get('deadline',''):
                        item['previousDeadline']=old.get('deadline','');item['deadlineChangedAt']=NOW
                        num_changed+=1;changed_ids.append(ident_key)
                    if not old:num_added+=1
                    existing[ident_key]=item
                # A scoped search cannot prove a missing job closed.
                outcomes.append({'company':company,'board':board,'sourceKey':key_for_board,'status':'partial','count':count,'checkedAt':NOW,'provider':provider,'warning':'UAE keyword scan; no closure inferred. '+('; '.join(warnings) if warnings else '')})
            except Exception as exc:
                outcomes.append({'company':company,'board':board,'sourceKey':key_for_board,'status':'failed','count':None,'checkedAt':NOW,'provider':provider,'error':str(exc)[:160]})
            continue
        if provider=='smartrecruiters':
            try:
                records=fetch_smartrecruiters(board)
                available=set();count=0
                for raw in records:
                    loc=raw.get('location') or {}
                    location=', '.join(str(loc.get(k) or '') for k in ('city','region','country') if loc.get(k))
                    if not relevant({'title':raw.get('name',''),'location':location},source_cfg):continue
                    item=smartrecruiters_normalize(raw,company,board)
                    if not item:continue
                    item['sourceKey']=key_for_board
                    if item['id'] in existing and existing[item['id']].get('sourceKey')!=key_for_board:
                        item['id']='smartrecruiters-'+hashlib.sha256((key_for_board+str(raw.get('id'))).encode()).hexdigest()[:18]
                    count+=1;old=existing.get(item['id'],{})
                    detail=smartrecruiters_details(board,raw.get('id')) if should_fetch_details(old) else {}
                    item['detailsCheckedAt']=NOW if detail else old.get('detailsCheckedAt','')
                    if detail.get('url','').startswith('https://'):item['url']=detail['url']
                    elif old.get('url'):item['url']=old['url']
                    item['publishedAt']=item.get('publishedAt') or old.get('publishedAt','')
                    item['description']=detail.get('description') or old.get('description','')
                    item['guidance']=cv_guidance(item['title'],item['description'])
                    item['firstSeen']=old.get('firstSeen',TODAY)
                    item['firstSeenAt']=old.get('firstSeenAt',NOW)
                    item['lastSeen']=TODAY;item['lastSeenAt']=NOW
                    item['deadline']=old.get('deadline','')
                    item['deadlineSource']=old.get('deadlineSource','')
                    if not old:num_added+=1
                    existing[item['id']]=item;available.add(item['id'])
                for key,old in existing.items():
                    if old.get('source')=='smartrecruiters' and old.get('sourceKey')==key_for_board and key not in available:
                        old['status']='not_in_latest_feed'
                outcomes.append({'company':company,'board':board,'sourceKey':key_for_board,'status':'ok','count':count,'checkedAt':NOW,'provider':provider,'totalBoardPostings':len(records)})
            except Exception as exc:
                outcomes.append({'company':company,'board':board,'sourceKey':key_for_board,'status':'failed','count':None,'checkedAt':NOW,'provider':provider,'error':str(exc)[:160]})
            continue
        if provider=='workday':
            try:
                records,base,scope=fetch_workday(source)
                available=set();count=0
                for raw in records:
                    normalized={'title':raw.get('title',''),'location':raw.get('locationsText','')}
                    if not relevant(normalized,source_cfg):continue
                    item=workday_normalize(raw,company,base)
                    if not item:continue
                    count+=1
                    # Preserve existing job IDs, including previously curated postings.
                    # Match within this board by requisition or canonical URL, not title.
                    item['sourceKey']=key_for_board
                    req=re.search(r'_([A-Za-z0-9-]+)$',str(raw.get('externalPath','')).rstrip('/'))
                    canonical=urlparse(item['url']).path.rstrip('/')
                    same_seed=next((j for j in existing.values()
                                    if j.get('company')==company
                                    and (j.get('sourceKey')==key_for_board or
                                         (j.get('source')=='curated' and not j.get('sourceKey')))
                                    and (urlparse(j.get('url','')).path.rstrip('/')==canonical
                                         or (req and urlparse(j.get('url','')).path.rstrip('/').endswith('_'+req.group(1))))),None)
                    if same_seed:item['id']=same_seed['id']
                    elif item['id'] in existing and existing[item['id']].get('sourceKey')!=key_for_board:
                        item['id']='workday-'+hashlib.sha256((key_for_board+str(raw.get('externalPath'))).encode()).hexdigest()[:18]
                    old=existing.get(item['id'],{})
                    item['firstSeen']=old.get('firstSeen',TODAY)
                    item['firstSeenAt']=old.get('firstSeenAt',NOW)
                    item['lastSeen']=TODAY
                    item['lastSeenAt']=NOW
                    # Workday's search endpoint usually omits posting dates. Keep
                    # a previously verified date from a curated employer link.
                    item['publishedAt']=item.get('publishedAt') or old.get('publishedAt','')
                    if old.get('eligibilityFlags'):
                        item['eligibilityFlags']=list(dict.fromkeys(item.get('eligibilityFlags',[])+old.get('eligibilityFlags',[])))
                    detail=workday_details(base,str(raw.get('externalPath') or '')) if should_fetch_details(old) else {}
                    item['detailsCheckedAt']=NOW if detail else old.get('detailsCheckedAt','')
                    official_date=exact_posting_date(detail.get('postedOn'),detail.get('datePosted'),detail.get('publishedAt'),raw.get('postedOn'),raw.get('datePosted'),raw.get('publishedAt'))
                    if official_date:
                        item['publishedAt']=official_date
                        item['publicationDateSource']='Employer Workday posting date'
                        item['publicationDateSourceUrl']=item['url']
                    else:
                        item['publicationDateSource']=old.get('publicationDateSource','')
                        item['publicationDateSourceUrl']=old.get('publicationDateSourceUrl','')
                    if old.get('startDate'):item['startDate']=old['startDate']
                    item['description']=re.sub(r'<[^>]*>',' ',str(detail.get('jobDescription') or ''))[:12000] or old.get('description','')
                    item['guidance']=cv_guidance(item['title'],item['description'])
                    item['eligibilityFlags']=list(dict.fromkeys(item.get('eligibilityFlags',[])+flags_from_title(item['title'],item['location'],item['description'])))
                    deadline=exact_iso_day(detail.get('applicationDeadline'),detail.get('validThrough'),raw.get('applicationDeadline'),raw.get('validThrough'))
                    item['deadline']=deadline or old.get('deadline','')
                    item['deadlineSource']='Employer Workday structured deadline' if deadline else old.get('deadlineSource','')
                    item['deadlineVerifiedAt']=TODAY if deadline else old.get('deadlineVerifiedAt','')
                    item['previousDeadline']=old.get('previousDeadline','')
                    item['deadlineChangedAt']=old.get('deadlineChangedAt','')
                    if old and deadline and deadline!=old.get('deadline',''):
                        item['previousDeadline']=old.get('deadline','');item['deadlineChangedAt']=NOW
                        num_changed+=1;changed_ids.append(item['id'])
                    if old.get('guidance'):item['guidance']=old['guidance']
                    if not old:num_added+=1
                    existing[item['id']]=item
                    available.add(item['id'])
                if scope=='complete':
                    for key,old in existing.items():
                        if old.get('source')=='workday' and old.get('sourceKey')==key_for_board and key not in available:
                            old['status']='not_in_latest_feed'
                outcomes.append({'company':company,'board':board,'sourceKey':key_for_board,'status':'ok' if scope=='complete' else 'partial',
                                 'count':count,'checkedAt':NOW,'provider':'workday',
                                 'totalBoardPostingsScanned':len(records),'scanMode':scope,
                                 'warning':'Geography keyword search may miss UAE jobs; do not infer absence.' if scope=='partial' else ''})
            except Exception as exc:
                outcomes.append({'company':company,'board':board,'sourceKey':key_for_board,'status':'failed','count':None,'checkedAt':NOW,'provider':'workday','error':str(exc)[:160]})
            continue
        if provider not in ('ashby','greenhouse'):
            outcomes.append({'company':company,'board':board,'sourceKey':key_for_board, 'status':'unsupported', 'count':0})
            continue
        url = ('https://api.ashbyhq.com/posting-api/job-board/'+quote(board,safe='')+'?includeCompensation=false'
               if provider=='ashby' else
               'https://boards-api.greenhouse.io/v1/boards/'+quote(board,safe='')+'/jobs?content=true')
        try:
            data=fetcher(url)
            if not isinstance(data.get('jobs'),list):
                raise ValueError('Employer public job API returned no jobs array')
            available=set(); count=0
            for raw in data['jobs']:
                if provider=='ashby':
                    if raw.get('isListed') is False or not relevant(raw,source_cfg): continue
                    item=normalize(raw,company)
                else:
                    location=raw.get('location') or {}
                    location=location.get('name','') if isinstance(location,dict) else str(location)
                    raw_normal={'location':location,'title':raw.get('title','')}
                    if not relevant(raw_normal,source_cfg):continue
                    item=greenhouse_normalize(raw,company)
                if not item: continue
                count+=1
                # Match previously-curated direct posting so application notes don't fork.
                canonical=item['url'].split('?')[0].rstrip('/')
                same_seed=next((j for j in existing.values() if j.get('company')==company
                                and j.get('url','').split('?')[0].rstrip('/')==canonical),None)
                if same_seed and (not same_seed.get('sourceKey') or same_seed.get('sourceKey')==key_for_board): item['id']=same_seed['id']
                item['sourceKey']=key_for_board
                if item['id'] in existing and existing[item['id']].get('sourceKey') not in ('',key_for_board):
                    item['id']=provider+'-'+hashlib.sha256((key_for_board+canonical).encode()).hexdigest()[:18]
                available.add(item['id'])
                old=existing.get(item['id'],{})
                if not item.get('description') and old.get('description'):
                    item['description']=old['description']; item['guidance']=old.get('guidance',cv_guidance(item['title'],old['description']))
                item['publishedAt']=item.get('publishedAt') or old.get('publishedAt','')
                item['firstSeen']=old.get('firstSeen',TODAY)
                item['firstSeenAt']=old.get('firstSeenAt',NOW)
                item['lastSeen']=TODAY
                item['lastSeenAt']=NOW
                # Most public APIs do not publish deadlines. Never infer a closing date.
                # If a feed provides a structured ISO deadline, use it and audit changes.
                raw_deadline = raw.get('applicationDeadline') or raw.get('validThrough') or ''
                parsed_deadline = str(raw_deadline)[:10] if re.match(r'^\d{4}-\d{2}-\d{2}',str(raw_deadline)) else ''
                new_deadline=parsed_deadline or old.get('deadline','')
                if old and parsed_deadline and parsed_deadline != old.get('deadline',''):
                    item['previousDeadline']=old.get('deadline','')
                    item['deadlineChangedAt']=NOW
                    num_changed+=1;changed_ids.append(item['id'])
                else:
                    item['previousDeadline']=old.get('previousDeadline','')
                    item['deadlineChangedAt']=old.get('deadlineChangedAt','')
                item['deadline']=new_deadline
                item['deadlineSource']='employer feed' if parsed_deadline else old.get('deadlineSource','')
                item['deadlineVerifiedAt']=TODAY if parsed_deadline else old.get('deadlineVerifiedAt','')
                if old and old.get('status') == 'not_in_latest_feed':item['relistedAt']=NOW
                else:item['relistedAt']=old.get('relistedAt','')
                if not old:num_added+=1
                existing[item['id']]=item
            for key, old in existing.items():
                if old.get('source')==provider and old.get('sourceKey')==key_for_board and key not in available:
                    old['status']='not_in_latest_feed'
            outcomes.append({'company':company,'board':board,'sourceKey':key_for_board,'status':'ok','count':count,'checkedAt':NOW,'provider':provider})
        except Exception as exc:
            outcomes.append({'company':company,'board':board,'sourceKey':key_for_board,'status':'failed','count':None,'checkedAt':NOW,'provider':provider,'error':str(exc)[:160]})
    good=any(x['status'] in ('ok','partial') for x in outcomes)
    attempted=sum(x['status']!='deferred' for x in outcomes)
    for row in outcomes:
        prev=previous_health.get(row['sourceKey'],{})
        row['lastSuccessAt']=NOW if row['status'] in ('ok','partial') else prev.get('lastSuccessAt') or (prev.get('checkedAt') if prev.get('status') in ('ok','partial') else None)
    # Preserve the last scan results for feeds outside this time slot.
    merged={**previous_health,**{x['sourceKey']:x for x in outcomes}}
    outcomes=[merged[source_key(f)] for f in cfg['feeds'] if source_key(f) in merged]
    for row in outcomes:
        if row['status'] in ('ok','partial') and time.time()-iso_timestamp(row.get('checkedAt'))>36*3600:
            row['status']='stale';row['error']='Last successful scan is older than 36 hours'
    # Retain application-linked metadata across all provider normalizations.
    for j in existing.values():
        if j.get("boardSeenAt")==NOW:j["status"]="active"
        old=next((x for x in doc.get('jobs',[]) if x.get('id')==j.get('id')), {})
        for k in ('startDate','endDate','boardUrl','boardSeenAt','deadlineUrl','mirrorKey','directoryOnly','reviewRequired','criteria','publicationDateSource','publicationDateSourceUrl','deadlineVerifiedAt','previousDeadline','deadlineChangedAt','detailsCheckedAt','legacyIndex','descriptionSourceUrl','requisitionId','manualVerifiedAt','closedVerifiedAt','closureSourceUrl','mirrorPrimary','scopeExcluded','scopeExcludeReason'):
            if k not in j and k in old:j[k]=old[k]
        # A listing-page link alone does not override a direct employer closure notice.
        if old.get('manualVerifiedAt'):
            j['eligibilityFlags']=list(dict.fromkeys(old.get('eligibilityFlags',[])+j.get('eligibilityFlags',[])))
        if j.get('closedVerifiedAt') and not (j.get('manualVerifiedAt','')>j['closedVerifiedAt']):
            j['status']='closed'
    meta={'generatedAt':NOW,'lastAttemptAt':NOW,
          'lastSuccessfulAt':NOW if good else previous.get('lastSuccessfulAt'),
          'scanMode':scan_mode,'feedsAttemptedLastRun':attempted,'configuredFeeds':len(cfg['feeds']),
          'hostCooldowns':{h:u for h,u in HOST_COOLDOWNS.items() if u>time.time()},'workdayCooldownUntil':WORKDAY_COOLDOWN_UNTIL if WORKDAY_COOLDOWN_UNTIL>time.time() else 0,
          'newRolesLastRun':num_added,'deadlineChangesLastRun':num_changed,'deadlineChangedIds':changed_ids,'sources':outcomes,
          'note':'Only successfully completed full-board scans are comprehensive for a configured feed. Workday geographic fallback scans are partial and may miss UAE jobs. Other employer portals need separate monitoring; missing deadlines remain blank.',
          'sourceCoverage':'Verified complete: '+', '.join(x['company'] for x in outcomes if x['status']=='ok')+'. Geographic partial: '+', '.join(x['company'] for x in outcomes if x['status']=='partial')+'. Other employers: official career portals.'}
    doc={'meta':meta,'jobs':sorted(existing.values(),key=lambda x:(x.get('status')!='active', str(x.get('company','')),str(x.get('title',''))))}
    path.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
    print(f'Checked {len(outcomes)} sources; {sum(x["status"]=="ok" for x in outcomes)} complete and {sum(x["status"]=="partial" for x in outcomes)} partial; {num_added} newly discovered roles; {num_changed} deadline changes')
    for row in outcomes: print(f'  {row["company"]}: {row["status"]} ({row.get("count")})')
    # No failed scrape should break publishing, as long as the existing JSON stays usable.
    return doc

if __name__=='__main__': update(scan_mode=os.environ.get('ATLAS_SCAN_MODE','all'))

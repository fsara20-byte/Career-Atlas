#!/usr/bin/env python3
"""Bounded discovery of official career routes. Discovery leads are never verified
vacancies, and a reachable homepage/empty/partial response is not a zero-job scan.
"""
from __future__ import annotations
import concurrent.futures, hashlib, html, ipaddress, json, os, re, threading, time
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlparse, urlunparse, parse_qsl, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.robotparser import RobotFileParser

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data/discovery.json'
NOW=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z')
AGENT='CareerAtlas'
UA={'User-Agent':'CareerAtlas/2.0 (public employer career route discovery)','Accept':'text/html,application/xhtml+xml,application/json'}
MAX_PAGES=3
MAX_BYTES=800000
MAX_ROUTES=16
MAX_JOBS=100
MAX_REDIRECTS=3
MAX_QUEUE=MAX_ROUTES
ROBOTS={}
HOST_NEXT={}
HOST_COOLDOWN={}
LOCK=threading.RLock()
ATS_HOSTS={
    'workday':('myworkdayjobs.com',), 'greenhouse':('boards.greenhouse.io','job-boards.greenhouse.io','boards-api.greenhouse.io'),
    'ashby':('jobs.ashbyhq.com','api.ashbyhq.com'), 'lever':('jobs.lever.co','api.lever.co'),
    'smartrecruiters':('jobs.smartrecruiters.com','careers.smartrecruiters.com','api.smartrecruiters.com'),
    'workable':('apply.workable.com',), 'recruitee':('recruitee.com',), 'icims':('icims.com',),
    'oracle':('oraclecloud.com',), 'taleo':('taleo.net',), 'successfactors':('successfactors.com','successfactors.eu'),
    'teamtailor':('teamtailor.com',), 'eightfold':('eightfold.ai',)
}
CAREER=re.compile(r'(?i)(career|vacanc|job|opportunit|recruit|openings?|positions?|work.with.us|join.us|talent|apply|search)')
ROLE=re.compile(r'(?i)analyst|intern|consult|strateg|financ|bank|invest|risk|credit|valuation|treasury|research|transaction|advisory|graduate|feasibility')
LOCATION=re.compile(r'(?i)dubai|abu dhabi|united arab emirates|\buae\b')
TRANSIENT={'fetch_failed','rate_limited','robots_unavailable','budget_deferred'}
class Blocked(OSError):
    def __init__(self,status,message):self.status=status;super().__init__(message)
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def norm(url,base=None):
    """Public HTTPS only, no credentials/ports, no fragment or tracking query."""
    if not isinstance(url,str):return ''
    try:
        p=urlparse(urljoin(base or '',url.strip()))
        host=(p.hostname or '').lower().rstrip('.')
        if p.scheme!='https' or not host or '.' not in host or p.username or p.password or p.port not in (None,443):return ''
        try:ipaddress.ip_address(host);return ''
        except ValueError:pass
        if host.endswith(('.local','.localhost','.internal')):return ''
        q=urlencode([(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in ('fbclid','gclid','sessionid','token','auth','access_token')])
        return urlunparse(('https',host,p.path or '/', '',q,''))
    except (TypeError,ValueError):return ''

def host_match(host,base):return host==base or host.endswith('.'+base)
def platform(url):
    host=urlparse(url).hostname or ''
    for key,domains in ATS_HOSTS.items():
        if any(host_match(host,d) for d in domains):
            if key=='oracle' and not re.search(r'(^|\.)fa\.',host):continue
            return key
    return ''

def tenant(url):
    p=urlparse(url);provider=platform(url);parts=[x for x in p.path.split('/') if x]
    if provider=='greenhouse' and p.hostname=='boards-api.greenhouse.io' and len(parts)>=3:return provider,parts[2].lower()
    if provider=='ashby' and p.hostname=='api.ashbyhq.com' and len(parts)>=3:return provider,parts[2].lower()
    if provider=='lever' and p.hostname=='api.lever.co' and len(parts)>=3:return provider,parts[2].lower()
    if provider in ('greenhouse','ashby','lever','smartrecruiters','workable') and parts:return provider,parts[0].lower()
    if provider:return provider,p.hostname
    return None

def linked_allowed(url,source,origin):
    if not allowed(url,origin):return False
    a,b=tenant(source),tenant(url)
    # Shared provider hosts must not cross into another tenant. Allow a
    # provider to link back to the original employer-owned site.
    return not (a and b and a!=b)

def employer_domain(url):
    host=(urlparse(url).hostname or '').lower()
    if platform(url):return host
    parts=host.split('.')
    if len(parts)<3:return host
    if '.'.join(parts[-2:]) in {'co.uk','co.ae','com.au','co.jp','com.sg','com.hk','com.cn','com.sa','co.in','com.my','co.za','com.br'}:return '.'.join(parts[-3:])
    # Conservative treatment of public hosting domains, e.g. github.io.
    if '.'.join(parts[-2:]) in {'github.io','wordpress.com','wixsite.com','webflow.io','notion.site','netlify.app','vercel.app'}:return host
    return '.'.join(parts[-2:])

def allowed(url,origin):
    if not norm(url):return False
    host=urlparse(url).hostname or ''
    orig=urlparse(origin).hostname or ''
    if platform(origin):
        # A configured ATS origin is already a trusted tenant; do not expand
        # to unrelated ATS tenant URLs on the same shared host unless directly linked.
        return host==orig or bool(platform(url))
    return host_match(host,employer_domain(origin)) or bool(platform(url))

def throttle(host,delay=.8):
    with LOCK:
        now=time.monotonic()
        if HOST_COOLDOWN.get(host,0)>now:raise Blocked('rate_limited','Provider cooldown respected')
        when=max(now,HOST_NEXT.get(host,0))
        HOST_NEXT[host]=when+delay
    if when>now:time.sleep(when-now)

def raw_fetch(url,limit=MAX_BYTES,delay=.8):
    host=urlparse(url).hostname
    throttle(host,delay)
    try:
        response=build_opener(NoRedirect()).open(Request(url,headers=UA),timeout=9)
    except HTTPError as exc:
        if exc.code in (301,302,303,307,308):
            return b'', '', exc.headers.get('Location'), False
        if exc.code==429:
            retry=exc.headers.get('Retry-After','')
            try:seconds=max(60,min(int(retry),86400))
            except ValueError:
                try:
                    from email.utils import parsedate_to_datetime
                    seconds=max(60,min((parsedate_to_datetime(retry)-datetime.now(timezone.utc)).total_seconds(),86400))
                except Exception:seconds=3600
            with LOCK:HOST_COOLDOWN[host]=time.monotonic()+seconds
            raise Blocked('rate_limited','HTTP 429; Retry-After respected') from exc
        raise
    with response as r:
        body=r.read(limit+1)
        return body[:limit],r.headers.get('Content-Type','').lower(),None,len(body)>limit

def robot_policy(url):
    p=urlparse(url);host=p.hostname;robot_url='https://'+host+'/robots.txt'
    with LOCK:cached=ROBOTS.get(host)
    if cached is not None:return cached
    try:
        body,ctype,redirect,truncated=raw_fetch(robot_url,limit=200000)
        # Do not silently treat off-domain or redirected robots as permission.
        if redirect or truncated or 'html' in ctype:raise Blocked('robots_unavailable','Robots rules redirected, incomplete or not plain text')
        parser=RobotFileParser();parser.set_url(robot_url);parser.parse(body.decode('utf-8','replace').splitlines())
        policy=parser
    except HTTPError as exc:
        if exc.code in (404,410):policy=True
        elif exc.code in (401,403):raise Blocked('robots_blocked','Robots access forbidden') from exc
        else:raise Blocked('robots_unavailable',f'Robots HTTP {exc.code}') from exc
    except Blocked:raise
    except OSError as exc:raise Blocked('robots_unavailable','Could not read robots rules') from exc
    with LOCK:ROBOTS[host]=policy
    return policy

def fetch(url,origin,accept_json=False):
    """Validate and check rules at every hop; no bypass or credentialed access."""
    current=norm(url);prior=current
    for _ in range(MAX_REDIRECTS+1):
        if not current or not linked_allowed(current,prior,origin):raise Blocked('untrusted_redirect','Redirect left official employer/ATS allowlist')
        policy=robot_policy(current)
        if policy is not True and not policy.can_fetch(AGENT,current):raise Blocked('robots_blocked','Robots disallows this path')
        delay=0.8 if policy is True else max(.8,float(policy.crawl_delay(AGENT) or policy.crawl_delay('*') or 0))
        if policy is not True:
            rate=policy.request_rate(AGENT) or policy.request_rate('*')
            if rate and rate.requests:delay=max(delay,rate.seconds/rate.requests)
        if delay>10:raise Blocked('budget_deferred','Robots crawl-delay exceeds bounded scan budget')
        body,ctype,redirect,truncated=raw_fetch(current,delay=delay)
        if redirect:prior=current;current=norm(redirect,current);continue
        if accept_json:
            if 'json' not in ctype:raise ValueError('Expected JSON response')
        elif 'html' not in ctype:raise ValueError('Expected HTML response')
        return body.decode('utf-8','replace'),current,truncated
    raise Blocked('untrusted_redirect','Redirect limit exceeded')

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.links=[];self.jsonld=[];self.ld=False;self.buf=[];self.anchor=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='a' and a.get('href'):
            self.anchor=[a['href'],a.get('title',''),a.get('rel','')]
        if tag=='link' and a.get('href') and 'next' in a.get('rel','').lower():self.links.append((a['href'],'next','next'))
        if tag=='script' and a.get('type','').lower()=='application/ld+json':self.ld=True;self.buf=[]
    def handle_data(self,data):
        if self.ld:self.buf.append(data)
        if self.anchor:self.anchor[1]+=' '+data[:300]
    def handle_endtag(self,tag):
        if tag=='script' and self.ld:self.jsonld.append(''.join(self.buf));self.ld=False
        if tag=='a' and self.anchor:self.links.append(tuple(self.anchor));self.anchor=None

def extract_jobs(doc):
    if isinstance(doc,list):
        for x in doc:yield from extract_jobs(x)
    elif isinstance(doc,dict):
        typ=doc.get('@type',[])
        if isinstance(typ,str):typ=[typ]
        if any(str(t).split('/')[-1]=='JobPosting' for t in typ):yield doc
        for k in ('@graph','itemListElement','item','mainEntity'):
            if k in doc:yield from extract_jobs(doc[k])

def structured_links(doc):
    if isinstance(doc,list):
        for x in doc:yield from structured_links(x)
    elif isinstance(doc,dict):
        typ=doc.get('@type',[])
        if isinstance(typ,str):typ=[typ]
        if any(str(t).split('/')[-1] in ('JobPosting','ListItem','ItemList') for t in typ):
            for k in ('url','sameAs','@id','item'):
                val=doc.get(k)
                if isinstance(val,str):yield val
        for k in ('@graph','itemListElement','item','mainEntity'):
            if k in doc:yield from structured_links(doc[k])

def route_links(parser,final,origin):
    candidates=[]
    for link,label,rel in parser.links:
        dest=norm(link,final)
        if not dest or not linked_allowed(dest,final,origin):continue
        p=urlparse(dest)
        nxt='next' in rel.lower().split() or label.strip().lower() in ('next','next page','›','»')
        if nxt or platform(dest) or CAREER.search(p.path+' '+label):
            # Not arbitrary site search, login, application submission, or social links.
            if re.search(r'(?i)/(?:login|register|sign-in|signin|submit|apply-now)(?:/|$)',p.path):continue
            candidates.append((dest,'pagination' if nxt else 'linked_ats' if platform(dest) else 'official_career_link'))
    for raw in parser.jsonld:
        try:
            for link in structured_links(json.loads(raw)):
                dest=norm(link,final)
                if dest and linked_allowed(dest,final,origin):candidates.append((dest,'structured_link'))
        except (ValueError,TypeError):pass
    # Stable de-dup; actual ATS board and pagination outrank broad landing links.
    priority={'linked_ats':0,'pagination':1,'structured_link':2,'official_career_link':3}
    return sorted(dict((u,t) for u,t in reversed(candidates)).items(),key=lambda p:priority[p[1]])[:MAX_ROUTES]

def public_feed(url):
    """Known read-only provider feeds, derived solely from linked tenant URLs."""
    p=urlparse(url);host=p.hostname;parts=[x for x in p.path.split('/') if x]
    if not parts or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',parts[0]):return None
    tenant=parts[0]
    if host in ('boards.greenhouse.io','job-boards.greenhouse.io') and tenant not in ('embed','jobs'):
        return ('greenhouse','https://boards-api.greenhouse.io/v1/boards/'+tenant+'/jobs?content=true')
    if host=='jobs.lever.co':
        return ('lever','https://api.lever.co/v0/postings/'+tenant+'?mode=json')
    if host=='jobs.ashbyhq.com':
        return ('ashby','https://api.ashbyhq.com/posting-api/job-board/'+tenant)
    return None

def location_of(job):
    raw=job.get('jobLocation') or job.get('location') or (job.get('categories') or {}).get('location','')
    if isinstance(raw,str):return raw
    if isinstance(raw,dict):raw=[raw]
    out=[]
    if isinstance(raw,list):
        for item in raw:
            if isinstance(item,str):out.append(item)
            elif isinstance(item,dict):
                address=item.get('address') or item
                if isinstance(address,dict):out.append(' '.join(str(address.get(k) or '') for k in ('addressLocality','addressRegion','addressCountry','name')))
    return ' '.join(out)

def job_candidate(name,job,origin,final,source):
    title=str(job.get('title') or job.get('text') or '')
    location=location_of(job)
    link=norm(job.get('url') or job.get('absolute_url') or job.get('hostedUrl') or job.get('jobUrl') or job.get('sameAs') or '',final)
    if not link or not linked_allowed(link,final,origin) or not LOCATION.search(location) or not ROLE.search(title):return None
    return {'id':'discovery-'+hashlib.sha256((name+link).encode()).hexdigest()[:18],
            'company':name,'title':title,'url':link,'location':location,
            'description':re.sub('<[^>]+>',' ',html.unescape(str(job.get('description') or job.get('content') or job.get('descriptionHtml') or '')))[:12000],
            'deadline':str(job.get('validThrough') or '')[:10],'publishedAt':str(job.get('datePosted') or '')[:10],
            'status':'needs_verification','source':source,'discoveredAt':NOW}

def feed_jobs(provider,doc):
    if provider=='lever':
        if not isinstance(doc,list):raise ValueError('Invalid Lever response')
        return doc
    if not isinstance(doc,dict) or not isinstance(doc.get('jobs'),list):raise ValueError('Invalid provider response')
    return doc['jobs']

def check(c,previous=None,configured=None):
    previous=previous or {};configured=configured or []
    name=c['name'];url=c.get('url','');start=norm(url)
    r={'company':name,'careersUrl':url,'checkedAt':NOW,'lastAttemptAt':NOW,
       'lastSuccessAt':previous.get('lastSuccessAt'),
       'lastReachableAt':previous.get('lastReachableAt'),
       'status':'unverified','jobs':[],'detectedPlatforms':[],'routes':[],'evidence':[],
       'pagesAttempted':0,'pagesFetched':0,'completeVacancyScan':False,'matchingJobs':None}
    if not start:r['status']='invalid_official_url';r['error']='No usable official HTTPS careers URL';return r
    queue=[(start,'configured_careers_url')];queued={start};seen=set();jobs={};routes={}
    def add_route(u,reason,found_on):
        if not u:return
        if len(routes)<MAX_ROUTES or u in routes:
            routes.setdefault(u,{'url':u,'provider':platform(u) or 'official_page','evidence':reason,'foundOn':found_on})
    add_route(start,'configured_careers_url',start)
    failures=[];fingerprints=[];provider_evidence=0;structured_evidence=0
    configured_tenants={(f.get('provider'),str(f.get('board','')).lower()) for f in configured}
    def add_feed(api,found_on,next_items):
        # The main collector handles exact configured tenant endpoints. Discovery
        # still records the official route but does not duplicate that API call.
        integrated=tenant(api) in configured_tenants
        add_route(api,'configured_provider_feed' if integrated else 'public_provider_feed',found_on)
        if not integrated and api not in queued:
            queued.add(api);next_items.append((api,'provider_feed'))
    while queue and r['pagesAttempted']<MAX_PAGES and len(jobs)<MAX_JOBS:
        target,reason=queue.pop(0)
        if target in seen:continue
        seen.add(target);r['pagesAttempted']+=1
        try:
            text,final,truncated=fetch(target,start,accept_json=reason=='provider_feed')
            r['pagesFetched']+=1;r['lastReachableAt']=NOW
            add_route(final,'resolved_official_route',target)
            if len(r['evidence'])<MAX_ROUTES:r['evidence'].append({'url':final,'kind':reason,'outcome':'partial_response' if truncated else 'reachable'})
            local_jobs=[]
            if reason=='provider_feed':
                if truncated:raise ValueError('Provider response exceeds bounded size')
                provider=platform(final) or platform(target)
                local_jobs=feed_jobs(provider,json.loads(text));provider_evidence+=1
                fingerprints.append(hashlib.sha256(json.dumps([(str(j.get('id') or ''),str(j.get('title') or j.get('text') or ''),location_of(j)) for j in local_jobs if isinstance(j,dict)],sort_keys=True).encode()).hexdigest())
            else:
                parser=Links();parser.feed(text)
                for raw in parser.jsonld:
                    try:local_jobs.extend(extract_jobs(json.loads(raw)))
                    except (ValueError,TypeError):continue
                if local_jobs:structured_evidence+=len(local_jobs)
                discovered=route_links(parser,final,start)
                fingerprints.append(hashlib.sha256(json.dumps(sorted(discovered),ensure_ascii=False).encode()).hexdigest())
                next_items=[]
                feed=public_feed(final)
                if feed:
                    _,api=feed;add_feed(api,final,next_items)
                for dest,kind in discovered:
                    add_route(dest,kind,final)
                    # Do not crawl individual posting detail pages here.
                    if kind=='structured_link' or re.search(r'(?i)/(?:job|jobs|posting|position)/[0-9a-f-]{6,}(?:/|$)',urlparse(dest).path):continue
                    feed=public_feed(dest)
                    if feed:
                        _,api=feed;add_feed(api,dest,next_items)
                    if dest not in queued:queued.add(dest);next_items.append((dest,kind))
                # Prefer public provider feeds, then actual boards/pagination; never unlimited follow.
                queue.extend(sorted(next_items,key=lambda x:{'provider_feed':0,'linked_ats':1,'pagination':2}.get(x[1],3))[:max(0,MAX_QUEUE-len(queue))])
            for job in local_jobs[:MAX_JOBS]:
                if not isinstance(job,dict):continue
                row=job_candidate(name,job,start,final,'provider_discovery' if reason=='provider_feed' else 'jsonld_discovery')
                if row and len(jobs)<MAX_JOBS:jobs[row['id']]=row
            if truncated:failures.append({'url':final,'status':'partial_response','error':'Response byte limit reached'})
        except Exception as exc:
            status=exc.status if isinstance(exc,Blocked) else 'fetch_failed'
            failures.append({'url':target,'status':status,'error':str(exc)[:160]})
            if len(r['evidence'])<MAX_ROUTES:r['evidence'].append({'url':target,'kind':reason,'outcome':status})
    r['jobs']=list(jobs.values());r['routes']=list(routes.values())
    r['detectedPlatforms']=[{'platform':p,'example':next(x['url'] for x in r['routes'] if x['provider']==p)} for p in sorted({x['provider'] for x in r['routes'] if x['provider']!='official_page'})]
    r['failures']=failures[:MAX_ROUTES];r['pendingRoutes']=len(queue)
    if provider_evidence or structured_evidence:
        r['lastSuccessAt']=NOW
        r['status']='structured_jobs_found' if jobs else 'listing_evidence_found_no_verified_match'
    elif r['pagesFetched']:
        r['status']='routes_identified_unverified' if len(routes)>1 else 'page_reachable_no_verified_feed'
        r['accessNote']='HTML discovery found no listing evidence; page may be JS-only, blocked, or a non-listing landing page. Manual/official search follow-up required.'
    elif failures:
        r['status']=failures[0]['status'];r['error']=failures[0]['error']
    if fingerprints:
        r['fingerprint']=hashlib.sha256('|'.join(sorted(fingerprints)).encode()).hexdigest()
        r['changed']=None if not previous.get('fingerprint') else r['fingerprint']!=previous['fingerprint']
    else:r['fingerprint']=previous.get('fingerprint');r['changed']=None
    # Preserve last-seen route evidence on failures, never as current confirmation.
    known={x['url']:x for x in r['routes']}
    for x in previous.get('routes',[]):
        if x.get('url') and x['url'] not in known and len(known)<MAX_ROUTES:known[x['url']]={**x,'previouslySeen':True}
    r['routes']=list(known.values())
    if r['pagesFetched']==0 and previous.get('jobs'):
        r['previousCandidateCount']=len(previous['jobs'])
    r['retryRecommended']=r['status'] in TRANSIENT or bool(failures) or bool(queue) or r['status'] in ('routes_identified_unverified','page_reachable_no_verified_feed','invalid_official_url')
    if r['retryRecommended']:
        delay=24 if any(x['status'] in ('robots_blocked','robots_unavailable','rate_limited') for x in failures) else 6
        r['nextRetryAt']=(datetime.now(timezone.utc)+timedelta(hours=delay)).replace(microsecond=0).isoformat()
    if configured:r['configuredProviders']=sorted({f['provider'] for f in configured})
    return r

def main():
    companies=json.loads((ROOT/'data/companies.json').read_text());config=json.loads((ROOT/'config/sources.json').read_text())
    feeds={}
    for f in config.get('feeds',[]):feeds.setdefault(f['company'],[]).append(f)
    mode=os.environ.get('ATLAS_SCAN_MODE','all')
    full=mode in ('all','slot0')
    extra=[{'name':name,'url':url,'supplementary':True} for name,urls in config.get('official_discovery_pages',{}).items() for url in urls]
    prior={}
    if OUT.exists():
        try:prior={(r['company'],r['careersUrl']):r for r in json.loads(OUT.read_text()).get('results',[])}
        except (ValueError,OSError,KeyError):pass
    configured={(c['name'],c.get('url','')):c for c in companies+extra}
    # Daily official route scan of all employers; other slots only supplementary
    # and bounded due retries (never retry robots/rate-limit before nextRetryAt).
    targets=list(configured.values()) if full else extra[:]
    if not full:
        due=[configured[k] for k,r in prior.items() if k in configured and r.get('retryRecommended') and r.get('nextRetryAt') and r['nextRetryAt']<=NOW]
        targets=list({(c['name'],c.get('url','')):c for c in targets+due[:12]}.values())
    def run(c):
        key=(c['name'],c.get('url',''));old=prior.get(key,{})
        retry_at=old.get('nextRetryAt') or ''
        # ISO timestamps can differ in timezone spelling; compare parsed instants.
        try:future=datetime.fromisoformat(retry_at.replace('Z','+00:00'))>datetime.now(timezone.utc)
        except ValueError:future=False
        if old.get('status') in ('rate_limited','robots_blocked','robots_unavailable') and future:return old
        return check(c,old,feeds.get(c['name'],[]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        refreshed=list(pool.map(run,targets))
    merged={**{k:v for k,v in prior.items() if k in configured},**{(r['company'],r['careersUrl']):r for r in refreshed}}
    results=list(merged.values())
    report={'generatedAt':NOW,'employers':len(companies),'employerPages':len(results),'attemptedThisRun':sum(r.get('lastAttemptAt')==NOW for r in refreshed),
            'results':results,'note':'Official route discovery is not complete vacancy monitoring. Empty, failed, blocked and partial results mean unknown; candidate postings need verification.'}
    tmp=OUT.with_suffix('.tmp');tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');tmp.replace(OUT)
    print('Employer directory:',len(companies),'route records:',len(results),'attempted this run:',report['attemptedThisRun'])
    for status in sorted({r['status'] for r in results}):print(status,sum(r['status']==status for r in results))
    print('Unverified candidate postings:',sum(len(r.get('jobs',[])) for r in results))

if __name__=='__main__':main()

#!/usr/bin/env python3
"""Enrich the existing shortlist from official, individual job descriptions.
A listing/feed check is NOT a detail check. No inferred dates or closures.
Run after the broad collector: ATLAS_JD_LIMIT=28 python scripts/enrich_job_details.py
"""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
import json, os, re, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlencode, urlsplit, urljoin
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = 'CareerAtlas/3.0 (public official job detail monitor)'
FIELDS = ('publishedAt', 'deadline', 'description', 'eligibility')
MAX_BYTES = 2_500_000
MAX_PER_HOST = 5
RECHECK = 48 * 3600
BACKOFF = 24 * 3600
PLACE = re.compile(r'\b(?:Dubai|Abu Dhabi|United Arab Emirates|UAE|DIFC|ADGM)\b', re.I)
BLOCK = re.compile(r'access denied|verify (?:that )?you are human|captcha required|just a moment|security verification|robot check', re.I)
DETAIL_PATH = re.compile(r'/((?:jobs?|opp|opportunities|requisitions?|posting|position|vacanc(?:y|ies)|offre)/[^/?]+|j/[A-Za-z0-9-]+)', re.I)
ELIGIBLE_LINE = re.compile(r'\b(?:qualifications?|eligibility|eligible|penultimate|final.year|graduat(?:e|ing|ion)|student|bachelor|master|MBA|undergraduate|degree|GPA|years? (?:of )?(?:relevant |professional |work )?experience|experience (?:of |in )|work authori[sz]ation|right to work|visa|sponsor(?:ship)?|nationals?|citizen(?:ship)?|applications? (?:limit|cap|maximum)|(?:maximum|limit) of \w+ applications?|apply (?:for|to) (?:one|only|a maximum of)|only apply|languages?|fluent|available (?:to|from|for)|start date|commenc(?:e|ing)|duration)\b', re.I)
ROLE_HEADING = re.compile(r'\b(?:responsibilities|what you.ll do|your role|job description|about the role|role overview|qualifications|requirements|your profile|what we.re looking for|who you are|what you.ll need|skills (?:and|&) experience|eligibility|candidate profile)\b', re.I)
DATE_LABELS = {
    'publishedAt': r'(?:date posted|posted(?: date| on)?|posting date|publication date|published(?: date| on)?|date published|date of publication)',
    'deadline': r'(?:application(?:s)? (?:closing date|close date|deadline|end date)|closing date|close date|apply (?:by|before)|application(?:s)? close(?:s| on)?|deadline|last date to apply)'
}
MONTH = r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
DATE_EXPR = rf'(?:\d{{4}}-\d{{2}}-\d{{2}}(?:T[\d:.+-]+Z?)?|\d{{1,2}}(?:st|nd|rd|th)?[ -]{MONTH}[ .,-]+\d{{4}}|{MONTH}[ .-]+\d{{1,2}}(?:st|nd|rd|th)?(?:,)?[ ]+\d{{4}})'
SHARED_ATS = {
  'greenhouse': {'boards.greenhouse.io','job-boards.greenhouse.io','job-boards.eu.greenhouse.io','boards-api.greenhouse.io','boards-api.eu.greenhouse.io'},
  'smartrecruiters': {'jobs.smartrecruiters.com','careers.smartrecruiters.com','api.smartrecruiters.com'},
  'lever': {'jobs.lever.co','api.lever.co','jobs.eu.lever.co','api.eu.lever.co'},
  'workable': {'apply.workable.com','www.workable.com'},
  'ashby': {'jobs.ashbyhq.com'}
}
class DetailUnavailable(Exception): pass
class Throttled(DetailUnavailable):
    def __init__(self, host, seconds, why):
        super().__init__(why)
        self.host, self.seconds = host, seconds

def utcstamp(t=None):
    return datetime.fromtimestamp(time.time() if t is None else t, timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')

def timestamp(s):
    if isinstance(s, (int,float)): return float(s)
    try: return datetime.fromisoformat(str(s).replace('Z','+00:00')).timestamp()
    except (ValueError, TypeError, OverflowError): return 0

def exact_day(value):
    raw = str(value or '').strip()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:T[\d:.+-]+Z?)?', raw):
        try: return date.fromisoformat(raw[:10]).isoformat()
        except ValueError: return ''
    if not re.fullmatch(DATE_EXPR, raw, re.I): return ''
    normalized = re.sub(r'(?<=\d)(st|nd|rd|th)\b','',raw,flags=re.I).replace(',',' ').replace('.',' ').replace('-',' ')
    normalized = re.sub(r'\bSept\b','Sep',normalized,flags=re.I)
    normalized = ' '.join(normalized.split())
    for fmt in ('%d %b %Y','%d %B %Y','%b %d %Y','%B %d %Y'):
        try: return datetime.strptime(normalized,fmt).date().isoformat()
        except ValueError: pass
    return ''

def clean(s):
    return ' '.join(unescape(str(s or '')).replace('\xa0',' ').split())

def httpshost(url):
    try:
        x=urlsplit(url)
        if x.scheme!='https' or x.username or x.password or x.port not in (None,443): return ''
        host=(x.hostname or '').lower()
        return host if re.fullmatch(r'[a-z0-9.-]+\.[a-z]{2,}',host) else ''
    except (ValueError,TypeError): return ''

def configured_sources(company, cfg):
    return [x for x in cfg.get('feeds',[]) if x.get('company')==company]

def trusted_urls(job, cfg, companies):
    """Only employer-configured exact hosts, with tenant/site scoping for shared ATSs."""
    company=job.get('company')
    sources=configured_sources(company,cfg)
    hosts=set()
    boards={}
    for s in sources:
        provider=s.get('provider','')
        for raw in (s.get('url'), 'https://'+s['host'] if s.get('host') else '', *['https://'+h for h in s.get('allowedHosts',[])]):
            if raw and httpshost(raw): hosts.add(httpshost(raw))
        if provider in SHARED_ATS and s.get('board'):
            boards.setdefault(provider,set()).add(str(s['board']).lower())
            hosts.update(SHARED_ATS[provider])
    for co in companies:
        if co.get('name')==company and httpshost(co.get('url','')): hosts.add(httpshost(co['url']))
    for url in cfg.get('official_discovery_pages',{}).get(company,[]):
        if httpshost(url): hosts.add(httpshost(url))
    original=job.get('url','')
    orig_host=httpshost(original)
    def check(url):
        host=httpshost(url)
        if host not in hosts or not host: return False
        path=unquote(urlsplit(url).path).lower()
        for provider,domains in SHARED_ATS.items():
            if host not in domains: continue
            names=boards.get(provider,set())
            if not names: return False
            seg=[x for x in path.split('/') if x]
            if provider=='greenhouse':
                board=seg[2] if len(seg)>2 and seg[:2]==['v1','boards'] else (seg[0] if seg else '')
                return board in names
            if provider=='smartrecruiters':
                board=seg[2] if len(seg)>2 and seg[:2]==['v1','companies'] else (seg[0] if seg else '')
                return board in names
            if provider=='lever':
                board=seg[2] if len(seg)>2 and seg[:2]==['v0','postings'] else (seg[0] if seg else '')
                return board in names
            if provider=='ashby':
                return bool(seg and seg[0] in names)
            if provider=='workable':
                if len(seg)>=2 and seg[0]=='j':
                    # Short URLs are company-unscoped. Trust only the original URL
                    # that our own configured Workable feed published, not a redirect.
                    return (urlsplit(url).path==urlsplit(original).path and host==orig_host
                            and job.get('source')=='workable' and str(job.get('sourceKey','')).split('|')[-1].lower() in names)
                if len(seg)>=3 and seg[:2]==['api','accounts']: return seg[2] in names
                return bool(seg and seg[0] in names)
        if host.endswith('.myworkdayjobs.com'):
            sites={str(s.get('site','')).lower() for s in sources if s.get('host')==host}
            return any(x in sites for x in path.split('/'))
        if host.endswith('.oraclecloud.com'):
            sites={str(s.get('site','')).lower() for s in sources if s.get('host')==host}
            if '/hcmrestapi/' in path: return any(('sitenumber='+x) in unquote(urlsplit(url).query.lower()) for x in sites)
            return any(x in sites for x in path.split('/'))
        return True
    return check, sources

def api_detail_url(job,sources):
    """Use only public, individual posting APIs on already-configured ATS tenants."""
    u=urlsplit(job.get('url','')); seg=[unquote(p) for p in u.path.split('/') if p]
    host=u.hostname or ''
    for s in sources:
        p=s.get('provider'); board=str(s.get('board',''))
        if p=='workday' and host==s.get('host') and s.get('site') in seg and 'job' in seg:
            ext='/'+'/'.join(quote(x,safe='-_.~') for x in seg[seg.index('job'):])
            return 'https://'+host+'/wday/cxs/'+quote(s['tenant'],safe='')+'/'+quote(s['site'],safe='')+ext
        if p=='oracle' and host==s.get('host') and 'job' in seg and seg[-1].isdigit() and s.get('site') in seg:
            params=urlencode({'onlyData':'true','expand':'all','finder':'ById;Id="'+seg[-1]+'",siteNumber='+str(s['site'])})
            return 'https://'+host+'/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails?'+params
        if not seg or seg[0].lower()!=board.lower(): continue
        if p=='greenhouse' and host in SHARED_ATS['greenhouse'] and len(seg)>=3 and seg[1]=='jobs' and seg[2].isdigit():
            api='boards-api.eu.greenhouse.io' if '.eu.' in host else 'boards-api.greenhouse.io'
            return 'https://'+api+'/v1/boards/'+quote(board,safe='')+'/jobs/'+seg[2]
        if p=='smartrecruiters' and host in SHARED_ATS['smartrecruiters'] and len(seg)>=2:
            ident=seg[1].split('-')[0]
            if re.fullmatch(r'\d{8,}',ident): return 'https://api.smartrecruiters.com/v1/companies/'+quote(board,safe='')+'/postings/'+ident
        if p=='lever' and host in SHARED_ATS['lever'] and len(seg)>=2 and re.fullmatch(r'[a-fA-F0-9-]{30,}',seg[1]):
            api='api.eu.lever.co' if '.eu.' in host else 'api.lever.co'
            return 'https://'+api+'/v0/postings/'+quote(board,safe='')+'/'+seg[1]
    return ''

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl): return None

def retry_after(header, now):
    try: return max(0,int(header or 0))
    except (ValueError,TypeError):
        try: return max(0,parsedate_to_datetime(header).timestamp()-now)
        except (ValueError,TypeError,OverflowError): return 0

class PoliteFetcher:
    def __init__(self, cooldowns=None, now=None, clock=time.time, sleeper=time.sleep, opener=None):
        self.cooldowns=cooldowns if cooldowns is not None else {}
        self.clock=clock; self.sleeper=sleeper
        self.opener=opener or build_opener(NoRedirect())
        self.robots={}; self.last={}; self.delays={}; self.count=Counter()
        self.now=clock() if now is None else now
    def request(self,url,accept):
        host=httpshost(url)
        if not host: raise DetailUnavailable('Unsafe URL')
        if timestamp(self.cooldowns.get(host,0))>self.clock():
            raise DetailUnavailable('Host cooldown; request not sent')
        pause=max(0,self.delays.get(host,1.25)-(self.clock()-self.last.get(host,0)))
        if pause: self.sleeper(pause)
        self.last[host]=self.clock()
        try:
            with self.opener.open(Request(url,headers={'User-Agent':USER_AGENT,'Accept':accept}),timeout=12) as response:
                data=response.read(MAX_BYTES+1)
                if len(data)>MAX_BYTES: raise DetailUnavailable('Detail response exceeded byte limit')
                return data.decode('utf-8','replace'),response.headers.get_content_type()
        except HTTPError as e:
            if e.code in (403,429):
                sec=max(BACKOFF,retry_after(e.headers.get('Retry-After') if e.headers else None,self.clock()))
                self.cooldowns[host]=max(self.clock()+sec,timestamp(self.cooldowns.get(host,0)))
                raise Throttled(host,sec,'HTTP '+str(e.code)+'; host cooldown recorded') from e
            raise
    def permitted(self,url):
        host=httpshost(url)
        if host not in self.robots:
            robots_url='https://'+host+'/robots.txt'
            try:
                raw,_=self.request(robots_url,'text/plain')
                if BLOCK.search(raw[:700]) or raw.lstrip().startswith('<'): raise DetailUnavailable('Robots policy unavailable')
            except HTTPError as e:
                if e.code not in (404,410): raise DetailUnavailable('Robots policy unavailable (HTTP '+str(e.code)+')') from e
                raw=''
            except URLError as e:
                raise DetailUnavailable('Robots policy unavailable') from e
            rp=RobotFileParser(); rp.set_url(robots_url); rp.parse(raw.splitlines())
            self.robots[host]=rp
            delay=rp.crawl_delay('CareerAtlas') or rp.crawl_delay('*') or 1.25
            rate=rp.request_rate('CareerAtlas') or rp.request_rate('*')
            if rate and rate.requests: delay=max(delay,rate.seconds/rate.requests)
            self.delays[host]=max(1.25,delay)
        if not self.robots[host].can_fetch('CareerAtlas',url): raise DetailUnavailable('Employer robots policy does not permit this URL')
    def fetch(self,url,allowed,accept='text/html,application/json'):
        # No redirect is followed before checking configured employer host, robots and cooldown.
        for _ in range(4):
            if not allowed(url): raise DetailUnavailable('Unverified employer/ATS destination')
            host=httpshost(url)
            if self.count[host]>=MAX_PER_HOST: raise DetailUnavailable('Per-host detail request limit')
            self.permitted(url)
            self.count[host]+=1
            try:
                text,mime=self.request(url,accept)
                return text,mime,url
            except HTTPError as e:
                if e.code not in (301,302,303,307,308): raise DetailUnavailable('HTTP '+str(e.code)+'; closure not inferred') from e
                target=e.headers.get('Location','')
                if not target: raise DetailUnavailable('Redirect without destination')
                url=urljoin(url,target)
        raise DetailUnavailable('Too many redirects')

class Document(HTMLParser):
    BLOCKS={'h1','h2','h3','h4','p','li','div','section','article','main','tr','td','br','dt','dd'}
    SKIP={'style','noscript','nav','header','footer','aside','svg','template'}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines=[]; self.buf=[]; self.h1=[]; self.in_h1=False
        self.title=[]; self.in_title=False; self.meta={}; self.jsonld=[]
        self.skip=[]; self.ld=None; self.in_script=False
    def flush(self):
        t=clean(' '.join(self.buf)); self.buf=[]
        if t: self.lines.append(t)
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='script':
            self.in_script=True
            if attrs.get('type','').split(';')[0].lower()=='application/ld+json': self.ld=[]
            return
        if tag in self.SKIP: self.flush(); self.skip.append(tag)
        if self.skip or self.in_script: return
        if tag in self.BLOCKS: self.flush()
        if tag=='h1': self.in_h1=True
        if tag=='title': self.in_title=True
        if tag=='meta':
            k=attrs.get('itemprop','').strip().lower()
            if k in ('dateposted','validthrough') and attrs.get('content'):
                self.meta.setdefault(k,[]).append(attrs['content'])
    def handle_data(self,data):
        if self.ld is not None: self.ld.append(data)
        if self.skip or self.in_script: return
        if self.in_h1: self.h1.append(data)
        if self.in_title: self.title.append(data); return
        self.buf.append(data)
    def handle_endtag(self,tag):
        if tag=='script':
            if self.ld is not None:
                try: self.jsonld.append(json.loads(''.join(self.ld)))
                except (ValueError,TypeError): pass
            self.in_script=False; self.ld=None; return
        if self.skip:
            if tag==self.skip[-1]: self.skip.pop()
            return
        if tag in self.BLOCKS: self.flush()
        if tag=='h1': self.in_h1=False
        if tag=='title': self.in_title=False

def lines_from_html(value):
    p=Document(); p.feed(str(value or '')); p.flush(); return p.lines

def job_nodes(value):
    if isinstance(value,list):
        for x in value: yield from job_nodes(x)
    elif isinstance(value,dict):
        types=value.get('@type',[])
        if types=='JobPosting' or isinstance(types,list) and 'JobPosting' in types: yield value
        for field in ('@graph','mainEntity','item','itemListElement'):
            if field in value: yield from job_nodes(value[field])

def title_matches(candidate, expected):
    def tok(t):return set(re.findall(r'\b[a-z0-9]+\b',clean(t).lower()))-{'the','and','at','of','in','for','dubai','uae','united','arab','emirates','abu','dhabi'}
    a,b=tok(candidate),tok(expected)
    return bool(a and b and len(a&b)>=min(2,len(b)) and len(a&b)>=.72*len(b))

def unique_date(values, today, kind):
    dates={};rejected=''
    for value,evidence in values:
        d=exact_day(value)
        if d and (kind!='publishedAt' or d<=today) and (kind!='deadline' or int(d[:4])<=int(today[:4])+5): dates[d]=clean(evidence)[:180]
        elif d and kind=='deadline' and int(d[:4])>int(today[:4])+5:
            rejected=clean(evidence)[:180]
    if len(dates)>1: return {'status':'unavailable','evidence':'Conflicting explicit '+kind+' dates on employer detail; manual verification required'}
    if dates:
        d,evidence=next(iter(dates.items()))
        return {'status':'verified','value':d,'evidence':evidence}
    if rejected:return {'status':'unavailable','evidence':'Implausible placeholder deadline rejected: '+rejected}
    return {'status':'not_disclosed'}

def date_text(lines,kind):
    label=DATE_LABELS[kind]
    candidates=[]
    for i,line in enumerate(lines):
        # Restrict to explicit labels, not incidental body text about unrelated dates.
        s=clean(line)
        combined=s
        if re.fullmatch(label+r'\s*[:–-]?',s,re.I) and i+1<len(lines):
            combined=s+' '+clean(lines[i+1])
        matches=re.finditer(rf'(?:^|\b){label}\s*[:–-]?\s*(?:(?:Mon(?:day)?|Tue(?:sday)?|Wed(?:nesday)?|Thu(?:rsday)?|Fri(?:day)?|Sat(?:urday)?|Sun(?:day)?),?\s+)?({DATE_EXPR})(?=$|\b)',combined,re.I)
        for m in matches: candidates.append((m[1],m[0]))
    return candidates

def eligibility(lines):
    # Text evidence, not assumptions. Preserve exact meaning within each short
    # condition; no inference regarding this candidate's personal eligibility.
    candidates=[]
    for line in lines:
        for piece in re.split(r'(?<=[.!?])\s+|[•;]\s*',clean(line)):
            if (ELIGIBLE_LINE.search(piece) and 15<=len(piece)<=420 and piece not in candidates
                    and not ROLE_HEADING.fullmatch(piece.strip(':'))):
                candidates.append(piece)
    return candidates[:16]

def eligibility_criteria(lines):
    # Only unambiguous conditions; full snippets remain available for ambiguous cases.
    t=' '.join(lines)
    out={}
    if re.search(r'(?:must|required|only|must be|you are|you will be)\b[^.]{0,65}\bpenultimate.year\b',t,re.I): out['study']='Penultimate'
    if re.search(r'(?:must|required|only|must be|you are|you will be)\b[^.]{0,65}\bfinal.year\b',t,re.I) and 'study' not in out:out['study']='Final'
    if re.search(r'\b(?:right|eligible|eligibility|authori[sz]ation)\s+to work\b|\b(?:work authori[sz]ation|work permit)\s+(?:required|mandatory)\b',t,re.I):out['work']=True
    m=re.search(r'(?:graduat(?:e|ing|ion)\s+(?:by|before|no later than|on or before)|degree completed by)\s+('+MONTH+r')\s+(\d{4})',t,re.I)
    if m:
        for f in ('%b %Y','%B %Y'):
            try:out['graduateBy']=datetime.strptime(' '.join(m.groups()).replace('Sept','Sep'),f).strftime('%Y-%m');break
            except ValueError:pass
    return out

def extract_html(raw,job,today,url):
    p=Document(); p.feed(raw); p.flush()
    if BLOCK.search(' '.join(p.lines)[:700]): raise DetailUnavailable('Employer security/challenge page')
    nodes=[x for data in p.jsonld for x in job_nodes(data)]
    matched=[x for x in nodes if title_matches(x.get('title',''),job.get('title',''))]
    # Multiple JobPosting records indicate a collection, not an individual JD.
    if len(nodes)>1: raise DetailUnavailable('Multiple postings; individual JD not established')
    if nodes and not matched: raise DetailUnavailable('JobPosting title does not match target')
    structured=matched[0] if matched else {}
    body=lines_from_html(structured.get('description','')) if structured else []
    headings=sum(bool(ROLE_HEADING.search(x)) for x in p.lines)
    title_ok=title_matches(' '.join(p.h1),job.get('title','')) or title_matches(' '.join(p.title),job.get('title',''))
    if not body:
        # A generic board, dynamic shell or redirect does not establish disclosure.
        u=urlsplit(url)
        if not DETAIL_PATH.search(u.path) or not title_ok or headings<2 or len(' '.join(p.lines))<450:
            raise DetailUnavailable('Readable individual JD not established')
        body=p.lines
    elif len(' '.join(body))<180:
        raise DetailUnavailable('Structured posting has no substantive job description')
    dates={}
    for k,key in (('publishedAt','datePosted'),('deadline','validThrough')):
        vals=[]
        if structured.get(key):vals.append((structured[key],'JobPosting.'+key+': '+str(structured[key])))
        # Only explicit JobPosting markup and clearly-labelled visible absolute dates.
        vals += [(x,'Employer itemprop '+key+': '+str(x)) for x in p.meta.get(key.lower(),[])]
        vals += date_text(p.lines,k)
        vals += date_text(body,k)
        dates[k]=unique_date(vals,today,k)
    return detail_result(body,dates,'JobPosting structured detail' if structured else 'Employer individual detail page')

def extract_api(raw,job,today,url):
    data=json.loads(raw)
    if not isinstance(data,dict):raise DetailUnavailable('Invalid posting detail response')
    u=urlsplit(url);host=u.hostname or ''
    description=[];vals={'publishedAt':[],'deadline':[]}; title=''
    def dates(o,pairs):
        for kind,keys in pairs:
            for k in keys:
                if o.get(k):vals[kind].append((o[k],'Employer posting API '+k+': '+str(o[k])))
    if host.endswith('.myworkdayjobs.com'):
        x=data.get('jobPostingInfo') or {};title=x.get('title','')
        description=lines_from_html(x.get('jobDescription',''))
        dates(x,[('publishedAt',('datePosted','postedOn','publishedAt')),('deadline',('applicationDeadline','validThrough'))])
    elif host.endswith('.oraclecloud.com'):
        items=data.get('items') or []
        if len(items)!=1:raise DetailUnavailable('Oracle posting ID not unique')
        x=items[0];title=x.get('Title') or x.get('RequisitionTitle') or ''
        description=lines_from_html(' '.join(str(x.get(k) or '') for k in ('ExternalDescriptionStr','ExternalDescription','Description','JobResponsibilities','JobQualifications','Qualifications','Responsibilities','ExternalResponsibilities','ExternalQualifications')))
        dates(x,[('publishedAt',('ExternalPostedStartDate','PostedDate','DatePosted')),('deadline',('ApplicationDeadline','ExternalPostedEndDate'))])
    elif host.startswith('boards-api.') or host=='boards-api.greenhouse.io':
        x=data; title=x.get('title','');description=lines_from_html(unescape(x.get('content','') or ''))
        # Greenhouse updated_at is never used as original publication.
        dates(x,[('publishedAt',('first_published','published_at','datePosted')),('deadline',('applicationDeadline','validThrough'))])
    elif host=='api.smartrecruiters.com':
        x=data;title=x.get('name','')
        sections=(x.get('jobAd') or {}).get('sections') or {}
        for key,value in sections.items():
            if isinstance(value,dict):description+=lines_from_html(value.get('text') or '')
            elif isinstance(value,str):description+=lines_from_html(value)
        dates(x,[('publishedAt',('releasedDate','datePosted')),('deadline',('applicationDeadline','validThrough'))])
    elif host in ('api.lever.co','api.eu.lever.co'):
        x=data;title=x.get('text','');description=lines_from_html(x.get('description',''))
        for part in x.get('lists') or []:
            if isinstance(part,dict):description+=lines_from_html(part.get('content') or '')
        dates(x,[('publishedAt',('datePosted','publishedAt')),('deadline',('applicationDeadline','validThrough'))])
    else:raise DetailUnavailable('Unsupported individual detail API')
    if not title_matches(title,job.get('title','')) or len(' '.join(description))<180:
        raise DetailUnavailable('Posting API did not establish substantive matching JD')
    for k in FIELDS[:2]: vals[k]+=date_text(description,k)
    return detail_result(description,{k:unique_date(v,today,k) for k,v in vals.items()},'Employer individual posting API')

def detail_result(lines,dates,method):
    body='\n'.join(dict.fromkeys(clean(x) for x in lines if clean(x)))
    conditions=eligibility(lines)
    dates['description']={'status':'verified','value':body[:800],'evidence':method}
    dates['eligibility']={'status':'verified','value':conditions,'evidence':'Explicit eligibility/requirement excerpts from individual JD'} if conditions else {'status':'not_disclosed'}
    return {'fields':dates,'description':body[:12000],'criteria':eligibility_criteria(conditions),'method':method}

def merge_field(old,current,url,now):
    # Preserve verified evidence even when a later detail is unreadable or silent.
    if current['status']!='verified' and old.get('status')=='verified':
        return {**old,'lastAttemptStatus':current['status'],'lastAttemptAt':now}
    field={**current,'sourceUrl':url,'lastAttemptStatus':current['status'],'lastAttemptAt':now}
    if current['status']=='verified':field['verifiedAt']=now
    return field

def record(job,out,url,now,error=None,delay=None):
    prior=job.get('jdCheck') or {}
    ok=out is not None
    fields=out['fields'] if ok else {k:{'status':'unavailable'} for k in FIELDS}
    merged={k:merge_field((prior.get('fields') or {}).get(k,{}),fields.get(k,{'status':'not_disclosed'}),url,now) for k in FIELDS}
    check={**prior,'status':'verified' if ok else 'unavailable','lastAttemptAt':now,'fields':merged}
    if ok:
        check.update(checkedAt=now,sourceUrl=url,method=out['method'])
        check.pop('error',None);check.pop('nextEligibleAt',None)
    else:
        check.update(error=clean(error)[:200])
        if delay:check['nextEligibleAt']=utcstamp(timestamp(now)+delay)
    job['jdCheck']=check
    if not ok:return
    for k in ('publishedAt','deadline','description'):
        field=fields[k]
        if field['status']!='verified': continue
        v=out.get('description',field['value']) if k=='description' else field['value']
        if k=='publishedAt':
            job.update(publishedAt=v,publicationDateSource='Employer JD: '+field['evidence'],publicationDateSourceUrl=url)
        elif k=='deadline':
            previous=job.get('deadline')
            if previous and previous!=v:job.update(previousDeadline=previous,deadlineChangedAt=now)
            job.update(deadline=v,deadlineSource='Employer JD: '+field['evidence'],deadlineUrl=url,deadlineVerifiedAt=now[:10])
        elif v:
            job.update(description=v,descriptionSourceUrl=url,detailsCheckedAt=now)
    if fields['eligibility']['status']=='verified':
        job['criteria']={**(job.get('criteria') or {}),**out.get('criteria',{})}
        flags=list(job.get('eligibilityFlags') or []);t=' '.join(fields['eligibility']['value'])
        if re.search(r'\b(?:UAE|Emirati) nationals?\s+only\b|\bonly (?:for )?(?:UAE|Emirati) nationals?\b',t,re.I):
            flags.append('UAE nationality required – verify citizenship against employer JD')
        if re.search(r'\bpenultimate.year\b',t,re.I): flags.append('Penultimate-year requirement stated in JD – verify degree eligibility')
        if re.search(r'\bfinal.year\b',t,re.I): flags.append('Final-year mentioned in JD – verify graduation date')
        job['eligibilityFlags']=list(dict.fromkeys(flags))

def candidate(job,today):
    if job.get('status')!='active' or job.get('scopeExcluded') or job.get('directoryOnly'):return False
    if job.get('mirrorPrimary') is False:return False
    if not PLACE.search(str(job.get('location',''))+' '+str(job.get('title',''))):return False
    years=[int(x) for x in re.findall(r'\b20\d{2}\b',str(job.get('title','')))]
    if years and max(years)<int(today[:4]):return False
    deadline=job.get('deadline')
    if exact_day(deadline) and deadline<today:return False
    return True

def scheduled_candidates(jobs,now):
    current=utcstamp(now);today=current[:10]
    todo=[]
    for j in jobs:
        if not candidate(j,today):continue
        check=j.get('jdCheck') or {}
        if not check:
            j['jdCheck']={'status':'pending','fields':{k:{'status':'pending'} for k in FIELDS}}
            check=j['jdCheck']
        previous=timestamp(check.get('lastAttemptAt'))
        if timestamp(check.get('nextEligibleAt'))>now:continue
        if previous and now-previous < (RECHECK if check.get('status')=='verified' else BACKOFF):continue
        recent=timestamp(j.get('firstSeenAt') or j.get('firstSeen'))
        priority=bool(re.search(r'(summer|off.cycle|intern|analyst|graduate)',str(j.get('title','')),re.I))
        todo.append((bool(previous),previous,not priority,-recent,str(j.get('id','')),j))
    return [x[-1] for x in sorted(todo,key=lambda x:x[:-1])]

def enrich(doc,cfg,companies,limit=28,fetcher=None,now=None):
    now=time.time() if now is None else now
    stamp=utcstamp(now);today=stamp[:10]
    meta=doc.setdefault('meta',{})
    # Reject implausible far-future system placeholders even when retained from a prior scan.
    for job in doc.get('jobs',[]):
        raw=exact_day(job.get('deadline'))
        if raw and int(raw[:4])>int(today[:4])+5:
            job['deadline']='';job['deadlineSource']='';job['deadlineVerifiedAt']='';job['deadlineUrl']=''
            check=job.get('jdCheck') or {}
            fields=check.get('fields') or {}
            old_field=fields.get('deadline') or {}
            fields['deadline']={'status':'unavailable','evidence':'Implausible placeholder deadline rejected: '+str(old_field.get('evidence') or raw)[:160], 'sourceUrl':old_field.get('sourceUrl') or job.get('url',''),'lastAttemptStatus':'unavailable','lastAttemptAt':stamp}
            check['fields']=fields;job['jdCheck']=check
    old=meta.get('jdEnrichment') or {}
    cooldowns={k:timestamp(v) for k,v in (old.get('hostCooldowns') or {}).items() if timestamp(v)>now}
    for k,v in (meta.get('hostCooldowns') or {}).items():
        if timestamp(v)>now:cooldowns[k]=max(cooldowns.get(k,0),timestamp(v))
    wd=timestamp(meta.get('workdayCooldownUntil'))
    if wd>now:
        for s in cfg.get('feeds',[]):
            h=s.get('host','')
            if h.endswith('.myworkdayjobs.com'):cooldowns[h]=max(wd,cooldowns.get(h,0))
    fetcher=fetcher or PoliteFetcher(cooldowns)
    counts=Counter();attempted=0;byhost=Counter()
    for job in scheduled_candidates(doc.get('jobs',[]),now):
        if attempted>=limit:break
        href=job.get('url',''); host=httpshost(href)
        allowed,sources=trusted_urls(job,cfg,companies)
        # Unsupported URLs are not fetched; keep a reason and retry later.
        if not allowed(href):
            record(job,None,href,stamp,'Employer/ATS URL is not confirmed by configured source',BACKOFF)
            counts['unverified_source']+=1;attempted+=1;continue
        api=api_detail_url(job,sources)
        if api and not allowed(api):api=''
        target=api or href;target_host=httpshost(target)
        # Respect collector restrictions on both the official posting and its API host.
        if max(cooldowns.get(host,0),cooldowns.get(target_host,0))>now:
            counts['cooldown_deferred']+=1;continue
        if byhost[target_host]>=MAX_PER_HOST or byhost[host]>=MAX_PER_HOST:
            counts['host_budget_deferred']+=1;continue
        attempted+=1;byhost[target_host]+=1
        try:
            raw,mime,final=fetcher.fetch(target,allowed)
            if mime=='application/json' or mime.endswith('+json'):
                out=extract_api(raw,job,today,final)
            elif mime in ('text/html','application/xhtml+xml'):
                out=extract_html(raw,job,today,final)
            else: raise DetailUnavailable('Unsupported content type')
            record(job,out,final,stamp);counts['verified']+=1
        except Throttled as e:
            cooldowns[e.host]=max(cooldowns.get(e.host,0),now+e.seconds)
            record(job,None,href,stamp,str(e),e.seconds);counts['throttled']+=1
        except (DetailUnavailable,HTTPError,URLError,OSError,ValueError,TypeError,KeyError) as e:
            record(job,None,href,stamp,str(e),BACKOFF);counts['unavailable']+=1
    active=[j for j in doc.get('jobs',[]) if candidate(j,today)]
    totals=Counter((j.get('jdCheck') or {}).get('status','pending') for j in active)
    fields={key:dict(Counter(((j.get('jdCheck') or {}).get('fields') or {}).get(key,{}).get('status','pending') for j in active)) for key in FIELDS}
    meta['hostCooldowns']={**(meta.get('hostCooldowns') or {}),**{k:v for k,v in cooldowns.items() if v>now}}
    meta['jdEnrichment']={'lastRunAt':stamp,'attempted':attempted,'eligibleActiveJobs':len(active),'outcomes':dict(counts),'statusCounts':dict(totals),'fieldStatusCounts':fields,'hostCooldowns':{k:v for k,v in cooldowns.items() if v>now},'note':'JD-only checks. Pending/unavailable are not evidence of missing dates or closure. Verified values are retained when later checks fail.'}
    return doc

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs',type=Path,default=ROOT/'data/jobs.json')
    p.add_argument('--config',type=Path,default=ROOT/'config/sources.json')
    p.add_argument('--companies',type=Path,default=ROOT/'data/companies.json')
    p.add_argument('--limit',type=int,default=int(os.environ.get('ATLAS_JD_LIMIT','28')))
    args=p.parse_args()
    doc=json.loads(args.jobs.read_text());cfg=json.loads(args.config.read_text());companies=json.loads(args.companies.read_text())
    enriched=enrich(doc,cfg,companies,max(0,min(args.limit,100)))
    temp=args.jobs.with_suffix('.json.jd-tmp')
    temp.write_text(json.dumps(enriched,indent=2,ensure_ascii=False)+'\n')
    temp.replace(args.jobs)
    print(json.dumps(enriched['meta']['jdEnrichment'],ensure_ascii=False))
if __name__=='__main__': main()

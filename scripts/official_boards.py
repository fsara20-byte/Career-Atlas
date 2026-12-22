"""Bounded discovery on employer-owned boards. Never infer a closure from these results."""
from datetime import datetime
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote, parse_qsl, urlencode
from urllib.request import Request, urlopen
import hashlib
import json
import re

PLACE = re.compile(r'\b(?:Dubai|Abu Dhabi|United Arab Emirates|UAE|DIFC|ADGM)\b', re.I)
LINK = re.compile(r'/(?:opp/\d+|jobs?/[^/?]+|vacanc(?:y|ies)/[^/?]+|job-detail/|careers/job/|position/|apply/\d+|opportunities/[^/]+|offre/|job-[\w-]+_\d+|posting/|requisition/|roles/\d+)', re.I)
BLOCK = re.compile(r'\b(?:access denied|verify (?:you are|that you are) human|captcha required|just a moment\.\.\.)\b',re.I)

def text(x):
    return ' '.join(re.sub('<[^>]+>', ' ', unescape(str(x or ''))).split())

def clean_url(url):
    u=urlsplit(url)
    path=re.sub(r'/(?:xf-[a-f0-9]+|user-\d+)(?=/)', '',u.path) if u.netloc.endswith('.tal.net') else u.path
    query=urlencode([(k,v) for k,v in parse_qsl(u.query) if not re.match(r'utm_|session|token|^source$|^referrer$',k,re.I)])
    return urlunsplit((u.scheme,u.netloc,path,query,''))

def identity(url):
    host=urlsplit(url).netloc.lower()
    path=unquote(urlsplit(url).path).rstrip('/')
    patterns=[('.tal.net',r'/opp/(\d+)'),('.myworkdayjobs.com',r'_([A-Za-z0-9-]+)$'),('jobs.smartrecruiters.com',r'/[^/]+/(\d{12,})'),('oraclecloud.com',r'/job/(\d+)')]
    for domain,pat in patterns:
        m=re.search(pat,path,re.I)
        if host.endswith(domain) and m:return host+'|'+m[1].lower()
    return clean_url(url).rstrip('/')

def allowed(link,hosts):
    u=urlsplit(link)
    return u.scheme=='https' and u.netloc.lower() in hosts and not u.username

def structured(o):
    if isinstance(o,list):
        for row in o:yield from structured(row)
    elif isinstance(o,dict):
        if 'JobPosting' in (o.get('@type') or []):yield o
        for key in ('@graph','itemListElement','item','mainEntity'):
            if key in o:yield from structured(o[key])

class Board(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]; self.active=None; self.jsonld=[]; self.ld=None
        self.skip=False; self.group=0; self.n=0; self.groups={}; self.visible=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag in ('script','style','noscript'):
            self.skip=True
            if d.get('type','').lower()=='application/ld+json':self.ld=[]
        if self.skip:return
        if tag in ('tr','li','article'):
            self.n+=1; self.group=self.n; self.groups[self.group]=[]
        if tag=='a' and d.get('href'):
            self.active=[d['href'],[],self.group,d.get('title','')]
    def handle_data(self,s):
        if self.ld is not None:self.ld.append(s)
        if self.skip:return
        if self.active:self.active[1].append(s)
        if self.group:self.groups[self.group].append(s)
        if s.strip():self.visible.append(s)
    def handle_endtag(self,tag):
        if tag=='script' and self.ld is not None:
            try:self.jsonld+=list(structured(json.loads(''.join(self.ld))))
            except (ValueError,TypeError):pass
            self.ld=None
        if tag in ('script','style','noscript'):self.skip=False
        if tag=='a' and self.active:
            self.links.append(self.active);self.active=None
        if tag in ('li','tr','article'):self.group=0

def day(raw):
    for fmt in ('%Y-%m-%d','%d %b %Y','%d %B %Y'):
        try:return datetime.strptime(raw,fmt).date().isoformat()
        except (ValueError,TypeError):pass
    return ''

def read_board(source):
    with urlopen(Request(source['url'], headers={'User-Agent':'CareerAtlas/2.0 (public employer careers directory)','Accept':'text/html'}),timeout=12) as resp:
        if resp.headers.get_content_type()!='text/html':raise ValueError('Expected HTML')
        return resp.read(1800000).decode('utf-8','replace'),resp.geturl()

def collect(source,accept,read=read_board):
    doc,final=read(source)
    hosts=set([source['host']]+source.get('allowedHosts',[]))
    if not allowed(final,hosts):raise ValueError('Unverified redirect destination')
    p=Board();p.feed(doc)
    if BLOCK.search(' '.join(p.visible)[:320]):raise ValueError('Board inaccessible')
    found={}; candidates=0
    def add(link,title,location,desc='',published='',deadline='',structured_record=False):
        nonlocal candidates
        url=clean_url(urljoin(final,link))
        if not link or not allowed(url,hosts) or not (structured_record or LINK.search(urlsplit(url).path)):return
        title=text(title)
        if not title or len(title)>300 or url==clean_url(final):return
        candidates+=1
        geo=PLACE.search(location)
        if not geo or not accept(title,geo[0]):return
        ident=identity(url)
        if ident in found:return
        found[ident]={'url':url,'title':title,'location':geo[0]+(', UAE' if geo[0].lower() in ('dubai','abu dhabi') else ''),'description':text(desc)[:12000],
                      'publishedAt':day(published),'deadline':day(deadline)}
    for j in p.jsonld:
        loc=json.dumps(j.get('jobLocation') or {},ensure_ascii=False)
        add(j.get('url',''),j.get('title'),loc,j.get('description'),str(j.get('datePosted',''))[:10],str(j.get('validThrough',''))[:10],True)
    for link,words,group,alt in p.links:
        label=text(' '.join(words)) or alt
        context=text(' '.join(p.groups.get(group,[])))
        if len(context)>640:context=''
        if not label or label.lower() in ('learn more','apply now','more details','view job','apply','view details'):
            label=unquote(urlsplit(link).path.split('/')[-2 if link.rstrip('/').endswith('en-GB') else -1]).replace('-',' ').strip()
            label=re.sub(r'^\d+ ','',label)
        deadline=re.search(r'Application Deadline\s*:?\s*(\d{1,2} [A-Za-z]+ \d{4})',context,re.I)
        place=label+' '+context
        # Accor publishes the property, city and country in each job slug.
        if source['host']=='careers.accor.com' and not PLACE.search(place):
            place+=' '+unquote(urlsplit(link).path).replace('-',' ')
        if source.get('city') and not PLACE.search(place) and urlsplit(source['url']).path==urlsplit(final).path:
            place+=' '+source['city']
        add(link,label,place,deadline=deadline[1] if deadline else '')
    if not candidates:raise ValueError('No readable posting links. Manual verification needed.')
    return list(found.values())

def merge(rows,source,existing,now,key,flags,programme):
    index={identity(j['url']):j for j in existing.values() if j.get('company')==source['company'] and j.get('url')}
    new=[];changed=[]
    for item in rows:
        uid=identity(item['url']);old=index.get(uid,{})
        ident=old.get('id') or 'board-'+hashlib.sha256((source['company']+uid).encode()).hexdigest()[:18]
        if not old:new.append(ident)
        desc=item['description'] or old.get('description','')
        title=old.get('title') or item['title']
        x={**old,'id':ident,'title':title,'company':source['company'],'url':item['url'],'location':old.get('location') or item['location'],
           'description':desc,'programme':old.get('programme') or programme(title),
           'source':old.get('source','official_board'),'sourceKey':old.get('sourceKey') or key,
           'sourceBoard':source['company'],'lastSeenAt':now,'lastSeen':now[:10],'boardSeenAt':now,'boardUrl':source['url'],
           'firstSeen':old.get('firstSeen') or now[:10],'firstSeenAt':old.get('firstSeenAt') or old.get('firstSeen') or now,
           'status':'active','eligibilityFlags':list(dict.fromkeys(old.get('eligibilityFlags',[])+flags(title,item['location'],desc)))}
        if item.get('publishedAt') and item['publishedAt']<=now[:10]:
            x.update(publishedAt=item['publishedAt'],publicationDateSource='Employer structured posting',publicationDateSourceUrl=item['url'])
        if item.get('deadline'):
            if old and old.get('deadline')!=item['deadline']:
                x.update(previousDeadline=old.get('deadline',''),deadlineChangedAt=now);changed.append(ident)
            x.update(deadline=item['deadline'],deadlineSource='Employer listings page',deadlineVerifiedAt=now[:10],deadlineUrl=source['url'])
        existing[ident]=x
    return new,changed

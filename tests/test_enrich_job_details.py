import json
from pathlib import Path
import sys
import unittest
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import enrich_job_details as jd

NOW=datetime(2026,12,27,12,tzinfo=timezone.utc).timestamp()
TODAY='2026-12-27'
JOB={'id':'one','company':'Example Bank','url':'https://careers.examplebank.com/jobs/one','title':'Investment Banking Summer Analyst 2027','location':'Dubai, UAE','status':'active'}
CFG={'feeds':[{'company':'Example Bank','provider':'official_board','board':'careers','host':'careers.examplebank.com','url':'https://careers.examplebank.com/jobs'}]}
COMPANIES=[{'name':'Example Bank','url':'https://careers.examplebank.com/'}]
DESCRIPTION='<h2>Responsibilities</h2><p>Analyze company statements, build financial models, and prepare research and presentations for transaction teams and corporate clients.</p><h2>Eligibility</h2><p>You must be in the penultimate year of university and graduate by December 2027.</p><p>UAE nationals only.</p><p>Right to work in Dubai.</p>'
def html(posted=None,deadline=None,extra='',title=JOB['title']):
    data={'@type':'JobPosting','title':title,'description':DESCRIPTION}
    if posted is not None:data['datePosted']=posted
    if deadline is not None:data['validThrough']=deadline
    return '<html><title>'+title+'</title><h1>'+title+'</h1><script type="application/ld+json">'+json.dumps(data)+'</script>'+extra+'</html>'
def fresh(**kwargs):return {**JOB,**kwargs}

class ParserTests(unittest.TestCase):
    def test_structured_date_and_eligibility(self):
        ret=jd.extract_html(html('2026-12-12','2027-01-31T23:59:00Z'),JOB,TODAY,JOB['url'])
        self.assertEqual(ret['fields']['publishedAt']['value'],'2026-12-12')
        self.assertEqual(ret['fields']['deadline']['value'],'2027-01-31')
        self.assertTrue(ret['fields']['eligibility']['value'])
        self.assertEqual(ret['criteria']['study'],'Penultimate')
        self.assertEqual(ret['criteria']['graduateBy'],'2027-12')
    def test_real_html_and_visible_dates(self):
        raw='<h1>'+JOB['title']+'</h1><div>Posted on</div><div>12 December 2026</div><p>Application deadline: Jan 31, 2027</p>'+DESCRIPTION+'<p>'+'This is a genuine full description. '*12+'</p>'
        ret=jd.extract_html(raw,JOB,TODAY,JOB['url'])
        self.assertEqual(ret['fields']['publishedAt']['value'],'2026-12-12')
        self.assertEqual(ret['fields']['deadline']['value'],'2027-01-31')
    def test_weekday_prefixed_employer_date_and_form_wrapped_detail(self):
        raw='<h1>'+JOB['title']+'</h1><form><div>Opening Date: Mon Nov 16, 2026</div><div>Closing Date: Sun Jan 31, 2027</div>'+DESCRIPTION+'<p>'+'This is a genuine full description. '*12+'</p></form>'
        ret=jd.extract_html(raw,JOB,TODAY,JOB['url'])
        self.assertEqual(ret['fields']['deadline']['value'],'2027-01-31')
        # Application opening is not necessarily original publication.
        self.assertEqual(ret['fields']['publishedAt']['status'],'not_disclosed')
    def test_implausible_century_placeholder_deadline(self):
        ret=jd.extract_html(html('2026-11-04','2126-11-04T09:48:11+00:00'),JOB,TODAY,JOB['url'])
        self.assertEqual(ret['fields']['deadline']['status'],'unavailable')
        self.assertNotIn('value',ret['fields']['deadline'])
        self.assertIn('placeholder',ret['fields']['deadline']['evidence'])
    def test_no_inferred_relative_dates_or_time_metadata(self):
        ret=jd.extract_html(html(extra='<meta property="article:published_time" content="2026-12-01"><p>Posted 3 days ago</p><p>Applications reviewed on a rolling basis</p>'),JOB,TODAY,JOB['url'])
        self.assertEqual(ret['fields']['publishedAt']['status'],'not_disclosed')
        self.assertEqual(ret['fields']['deadline']['status'],'not_disclosed')
    def test_future_publication_and_conflicting_dates(self):
        ret=jd.extract_html(html('2027-01-01','2027-01-31',extra='<p>Application deadline: January 20, 2027</p>'),JOB,TODAY,JOB['url'])
        self.assertEqual(ret['fields']['publishedAt']['status'],'not_disclosed')
        self.assertEqual(ret['fields']['deadline']['status'],'unavailable')
    def test_generic_listing_duplicate_jobposting_and_challenge_not_verified(self):
        for raw in ('<h1>Careers</h1><p>Find all our roles and apply now</p>','<h1>Access denied</h1>',
                    html(title='Marketing Manager'),
                    html()+html()):
            with self.subTest(raw=raw[:90]),self.assertRaises(jd.DetailUnavailable):
                jd.extract_html(raw,JOB,TODAY,JOB['url'])
    def test_greenhouse_updated_at_never_publication(self):
        raw=json.dumps({'title':JOB['title'],'content':DESCRIPTION,'updated_at':'2026-12-23T00:00:00Z'})
        ret=jd.extract_api(raw,JOB,TODAY,'https://boards-api.greenhouse.io/v1/boards/example/jobs/123')
        self.assertEqual(ret['fields']['publishedAt']['status'],'not_disclosed')
        self.assertEqual(ret['fields']['description']['status'],'verified')
    def test_workday_end_date_not_application_deadline(self):
        raw=json.dumps({'jobPostingInfo':{'title':JOB['title'],'jobDescription':DESCRIPTION,'postedOn':'Posted Today','endDate':'2027-07-01'}})
        ret=jd.extract_api(raw,JOB,TODAY,'https://bank.wd5.myworkdayjobs.com/wday/cxs/bank/External/job/Dubai/Analyst')
        self.assertEqual(ret['fields']['deadline']['status'],'not_disclosed')
        self.assertEqual(ret['fields']['publishedAt']['status'],'not_disclosed')
    def test_valid_exact_dates(self):
        for value in ('17 Jan 2027','January 17, 2027','2027-01-17','17th January 2027'):
            self.assertEqual(jd.exact_day(value),'2027-01-17')
        for value in ('Yesterday','17/01/2027','2027-02-31','January 2027','3 days ago'):
            self.assertEqual(jd.exact_day(value),'')

class TrustTests(unittest.TestCase):
    def test_no_unauthorized_host_or_credentials(self):
        allow,_=jd.trusted_urls(JOB,CFG,COMPANIES)
        self.assertTrue(allow(JOB['url']))
        self.assertFalse(allow('https://external.example.org/jobs/one'))
        self.assertFalse(allow('http://careers.examplebank.com/jobs/one'))
        self.assertFalse(allow('https://user@careers.examplebank.com/jobs/one'))
        self.assertFalse(allow('https://careers.examplebank.com:8080/jobs/one'))
    def test_shared_ats_scope_and_individual_api(self):
        cfg={'feeds':[{'company':'Example Bank','provider':'greenhouse','board':'example','url':'https://job-boards.greenhouse.io/example'}]}
        job=fresh(url='https://job-boards.greenhouse.io/example/jobs/123456')
        allow,sources=jd.trusted_urls(job,cfg,[])
        self.assertTrue(allow(job['url']))
        self.assertFalse(allow('https://job-boards.greenhouse.io/stranger/jobs/123456'))
        url=jd.api_detail_url(job,sources)
        self.assertEqual(url,'https://boards-api.greenhouse.io/v1/boards/example/jobs/123456')
        self.assertTrue(allow(url))
    def test_workday_tenant_scope(self):
        cfg={'feeds':[{'company':'Example Bank','provider':'workday','host':'bank.wd3.myworkdayjobs.com','tenant':'bank','site':'External','board':'External'}]}
        job=fresh(url='https://bank.wd3.myworkdayjobs.com/en-US/External/job/Dubai/Analyst_R1')
        allow,sources=jd.trusted_urls(job,cfg,[])
        url=jd.api_detail_url(job,sources)
        self.assertEqual(url,'https://bank.wd3.myworkdayjobs.com/wday/cxs/bank/External/job/Dubai/Analyst_R1')
        self.assertTrue(allow(url))
        self.assertFalse(allow('https://bank.wd3.myworkdayjobs.com/en-US/Other/job/Dubai/Analyst_R1'))
        self.assertFalse(allow('https://other.wd3.myworkdayjobs.com/en-US/External/job/Dubai/Analyst_R1'))

class Fake:
    def __init__(self,fn):self.fn=fn;self.calls=[]
    def fetch(self,url,allowed):
        self.calls.append(url)
        assert allowed(url)
        return self.fn(url)

def fake_ok(url):return html('2026-12-12','2027-01-31'),'text/html',url

class EnrichmentTests(unittest.TestCase):
    def test_success_and_old_verified_evidence_preserved_on_failed_attempt(self):
        doc={'meta':{},'jobs':[fresh()]}
        jd.enrich(doc,CFG,COMPANIES,fetcher=Fake(fake_ok),now=NOW)
        j=doc['jobs'][0]
        self.assertEqual(j['publishedAt'],'2026-12-12')
        self.assertEqual(j['deadline'],'2027-01-31')
        self.assertEqual(j['jdCheck']['status'],'verified')
        checked=j['jdCheck']['checkedAt']
        def fail(url):raise jd.DetailUnavailable('unreadable')
        jd.enrich(doc,CFG,COMPANIES,fetcher=Fake(fail),now=NOW+jd.RECHECK+10)
        self.assertEqual(j['deadline'],'2027-01-31')
        self.assertEqual(j['jdCheck']['checkedAt'],checked)
        self.assertEqual(j['jdCheck']['fields']['deadline']['status'],'verified')
        self.assertEqual(j['jdCheck']['fields']['deadline']['lastAttemptStatus'],'unavailable')
        self.assertEqual(j['status'],'active')
    def test_previously_captured_placeholder_is_removed(self):
        j=fresh(deadline='2126-11-04',jdCheck={'fields':{'deadline':{'status':'verified','value':'2126-11-04'}}})
        doc={'meta':{},'jobs':[j]}
        jd.enrich(doc,CFG,COMPANIES,limit=0,fetcher=Fake(fake_ok),now=NOW)
        self.assertEqual(j['deadline'],'')
        self.assertEqual(j['jdCheck']['fields']['deadline']['status'],'unavailable')
    def test_existing_dates_not_erased_by_missing_disclosure(self):
        j=fresh(deadline='2027-02-01',publishedAt='2026-11-11')
        doc={'meta':{},'jobs':[j]}
        jd.enrich(doc,CFG,COMPANIES,fetcher=Fake(lambda url:(html(),'text/html',url)),now=NOW)
        self.assertEqual(j['publishedAt'],'2026-11-11')
        self.assertEqual(j['deadline'],'2027-02-01')
        self.assertEqual(j['jdCheck']['fields']['deadline']['status'],'not_disclosed')
    def test_unavailable_no_fake_closed_no_jd_success(self):
        j=fresh()
        doc={'meta':{},'jobs':[j]}
        jd.enrich(doc,CFG,COMPANIES,fetcher=Fake(lambda url:('<h1>Careers</h1>','text/html',url)),now=NOW)
        self.assertEqual(j['status'],'active')
        self.assertEqual(j['jdCheck']['status'],'unavailable')
        self.assertNotIn('checkedAt',j['jdCheck'])
        self.assertEqual(j['jdCheck']['fields']['publishedAt']['status'],'unavailable')
    def test_throttle_does_not_fetch_second_role_on_same_host(self):
        j,k=fresh(),fresh(id='two',url='https://careers.examplebank.com/jobs/two')
        doc={'meta':{},'jobs':[j,k]}
        def no(url):raise jd.Throttled('careers.examplebank.com',jd.BACKOFF,'429')
        f=Fake(no)
        jd.enrich(doc,CFG,COMPANIES,fetcher=f,now=NOW)
        self.assertEqual(len(f.calls),1)
        self.assertEqual(doc['meta']['jdEnrichment']['outcomes']['cooldown_deferred'],1)
        self.assertEqual(j['jdCheck']['status'],'unavailable')
        self.assertEqual(k['jdCheck']['status'],'pending')
    def test_existing_collector_cooldown_and_per_host_limit(self):
        jobs=[fresh(id=str(i),url='https://careers.examplebank.com/jobs/'+str(i)) for i in range(9)]
        doc={'meta':{'hostCooldowns':{'careers.examplebank.com':NOW+10}},'jobs':jobs}
        f=Fake(fake_ok);jd.enrich(doc,CFG,COMPANIES,fetcher=f,now=NOW)
        self.assertEqual(f.calls,[])
        doc['meta']['hostCooldowns']={}
        f=Fake(fake_ok);jd.enrich(doc,CFG,COMPANIES,fetcher=f,now=NOW+20)
        self.assertEqual(len(f.calls),jd.MAX_PER_HOST)
        self.assertEqual(doc['meta']['jdEnrichment']['statusCounts']['pending'],4)
    def test_rotation_favors_never_checked_and_limit(self):
        a=fresh(id='a',url=JOB['url'],jdCheck={'status':'unavailable','lastAttemptAt':'2026-12-20T00:00:00Z','fields':{}})
        b=fresh(id='b',url='https://careers.examplebank.com/jobs/b')
        f=Fake(fake_ok);doc={'meta':{},'jobs':[a,b]}
        jd.enrich(doc,CFG,COMPANIES,limit=1,fetcher=f,now=NOW)
        self.assertEqual(f.calls,[b['url']])
        self.assertEqual(a['jdCheck']['status'],'unavailable')
    def test_no_requests_for_closed_expired_or_non_uae(self):
        jobs=[fresh(status='closed'),fresh(id='b',deadline='2026-12-01'),fresh(id='c',location='London'),fresh(id='d',scopeExcluded=True)]
        f=Fake(fake_ok);doc={'meta':{},'jobs':jobs}
        jd.enrich(doc,CFG,COMPANIES,fetcher=f,now=NOW)
        self.assertEqual(f.calls,[])

class NetworkPolicyTests(unittest.TestCase):
    class Headers(dict):
        def get_content_type(self):return self.get('Content-Type','text/plain')
    class Response:
        def __init__(self,body,headers):self.body=body;self.headers=headers
        def read(self,n):return self.body.encode()
        def __enter__(self):return self
        def __exit__(self,*args):pass
    class Opener:
        def __init__(self,fn):self.fn=fn;self.calls=[]
        def open(self,req,timeout):
            self.calls.append(req.full_url)
            return self.fn(req.full_url)
    def test_robots_disallow_and_redirect_blocked_before_request(self):
        origin='https://careers.examplebank.com'
        def respond(url):
            if url.endswith('/robots.txt'):return self.Response('User-agent: *\nDisallow: /private\n',self.Headers())
            if url.endswith('/jobs/one'):raise HTTPError(url,302,'redirect',self.Headers(Location='https://evil.example.org/jobs/2'),None)
            self.fail('Unexpected destination requested: '+url)
        op=self.Opener(respond)
        f=jd.PoliteFetcher({},clock=lambda:NOW,sleeper=lambda _:None,opener=op)
        allowed=lambda x:jd.httpshost(x)=='careers.examplebank.com'
        with self.assertRaisesRegex(jd.DetailUnavailable,'robots policy'):f.fetch(origin+'/private/one',allowed)
        with self.assertRaisesRegex(jd.DetailUnavailable,'Unverified'):f.fetch(origin+'/jobs/one',allowed)
        self.assertEqual(op.calls,[origin+'/robots.txt',origin+'/jobs/one'])
    def test_http_429_sets_cooldown_and_no_followup(self):
        origin='https://careers.examplebank.com'
        def respond(url):
            if url.endswith('/robots.txt'):return self.Response('User-agent: *\nDisallow:',self.Headers())
            raise HTTPError(url,429,'limited',self.Headers({'Retry-After':'172800'}),None)
        op=self.Opener(respond)
        cd={};f=jd.PoliteFetcher(cd,clock=lambda:NOW,sleeper=lambda _:None,opener=op)
        allowed=lambda x:jd.httpshost(x)=='careers.examplebank.com'
        with self.assertRaises(jd.Throttled):f.fetch(origin+'/jobs/one',allowed)
        self.assertEqual(cd['careers.examplebank.com'],NOW+172800)
        with self.assertRaisesRegex(jd.DetailUnavailable,'cooldown'):f.fetch(origin+'/jobs/two',allowed)
        self.assertEqual(op.calls,[origin+'/robots.txt',origin+'/jobs/one'])

if __name__=='__main__': unittest.main()

import tempfile, unittest, json, pathlib, sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import update_jobs

class UpdateJobTests(unittest.TestCase):
    def test_retrieves_only_relevant_jobs_and_keeps_seed(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            jobs=root/'jobs.json'; cfg=root/'cfg.json'
            jobs.write_text(json.dumps({'meta':{},'jobs':[{'id':'seed-a','source':'curated','url':'https://example.com','title':'Example'}]}))
            cfg.write_text(json.dumps({'feeds':[{'company':'Example','provider':'ashby','board':'example'},{'company':'Broken','provider':'ashby','board':'broken'}],
             'location_keywords':['dubai','uae','abu dhabi'], 'include_title_regex':r'(?i)\b(analyst|finance|strategy)\b'}))
            def fetch(url):
                if 'broken' in url: raise OSError('network down')
                return {'jobs':[
                  {'title':'Finance Analyst','location':'Dubai','jobUrl':'https://jobs.ashbyhq.com/example/123','isListed':True,'publishedAt':'2026-10-29T10:00:00Z'},
                  {'title':'Marketing Manager','location':'Dubai','jobUrl':'https://jobs.ashbyhq.com/example/333','isListed':True},
                  {'title':'Strategy Analyst','location':'Paris','jobUrl':'https://jobs.ashbyhq.com/example/456','isListed':True},
                  {'title':'Finance Analyst','location':'Dubai','jobUrl':'https://jobs.ashbyhq.com/example/secret','isListed':False}
                ]}
            new=update_jobs.update(jobs,cfg,fetch)
            self.assertEqual(len(new['jobs']),2)
            self.assertEqual(new['meta']['newRolesLastRun'],1)
            self.assertEqual(new['meta']['sources'][1]['status'],'failed')
            next_run=update_jobs.update(jobs,cfg,fetch)
            self.assertEqual(next_run['meta']['newRolesLastRun'],0)
            self.assertEqual(len(next_run['jobs']),2)
    def test_job_removed_from_successful_feed_is_not_declared_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);a=root/'j.json';b=root/'c.json'
            a.write_text(json.dumps({'meta':{},'jobs':[]}))
            b.write_text(json.dumps({'feeds':[{'company':'X','provider':'ashby','board':'x'}], 'location_keywords':['dubai'],'include_title_regex':r'(?i)finance'}))
            update_jobs.update(a,b,lambda _: {'jobs':[{'title':'Finance Analyst','location':'Dubai','jobUrl':'https://jobs.ashbyhq.com/x/123'}]})
            result=update_jobs.update(a,b,lambda _: {'jobs':[]})
            self.assertEqual(result['jobs'][0]['status'],'not_in_latest_feed')
if __name__=='__main__':unittest.main()

class GreenhouseTests(unittest.TestCase):
    def test_greenhouse_filters_uae_relevant_and_retains_seed(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d); a=root/'j.json';b=root/'c.json'
            seed={'id':'seed-sch','company':'Schonfeld','title':'Internship','source':'curated','url':'https://job-boards.greenhouse.io/schonfeld/jobs/123','deadline':''}
            a.write_text(json.dumps({'meta':{},'jobs':[seed]}))
            b.write_text(json.dumps({'feeds':[{'company':'Schonfeld','provider':'greenhouse','board':'schonfeld'}], 'location_keywords':['dubai'],'include_title_regex':r'(?i)\b(intern|analyst)\b'}))
            result=update_jobs.update(a,b,lambda u:{'jobs':[
                {'id':123,'title':'Investment Analyst Intern','location':{'name':'Dubai, UAE'},'absolute_url':'https://job-boards.greenhouse.io/schonfeld/jobs/123','updated_at':'2026-10-29'},
                {'id':124,'title':'Software Engineer','location':{'name':'Dubai'},'absolute_url':'https://job-boards.greenhouse.io/schonfeld/jobs/124'},
                {'id':125,'title':'Investment Analyst','location':{'name':'London'},'absolute_url':'https://job-boards.greenhouse.io/schonfeld/jobs/125'},
            ]})
            self.assertEqual(len(result['jobs']),1)
            self.assertEqual(result['jobs'][0]['id'],'seed-sch')
            self.assertEqual(result['jobs'][0]['source'],'greenhouse')
            self.assertEqual(result['jobs'][0]['publishedAt'],'')
            self.assertEqual(result['meta']['newRolesLastRun'],0)

class LegacyRecordTests(unittest.TestCase):
    def test_malformed_company_field_does_not_crash_sort(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);a=root/'j.json';b=root/'c.json'
            a.write_text(json.dumps({'meta':{},'jobs':[{'id':'legacy','company':{'name':'Legacy Company'},'title':'Legacy Role','source':'curated'}]}))
            b.write_text(json.dumps({'feeds':[],'location_keywords':['dubai'],'include_title_regex':r'(?i)finance'}))
            result=update_jobs.update(a,b,lambda u: {'jobs': []})
            self.assertEqual(len(result['jobs']),1)


class InvestmentSalesCoverageTests(unittest.TestCase):
    def test_excludes_explicit_nationality_only_and_past_intakes(self):
        cfg={'location_keywords':['dubai'], 'include_title_regex':r'(?i)(analyst|internship|graduate)'}
        self.assertFalse(update_jobs.relevant({'title':'Credit Analyst (UAE Nationals Only)','location':'Dubai'},cfg))
        self.assertFalse(update_jobs.relevant({'title':'2025 Wealth Internship','location':'Dubai'},cfg))
        self.assertTrue(update_jobs.relevant({'title':'Corporate Banking Summer Intern Analyst (UAE Nationals Preferred)','location':'Dubai'},cfg))
        self.assertIn('preferred',update_jobs.flags_from_title('Investment Analyst (UAE Nationals Preferred)')[0].lower())

    def test_market_sales_and_asset_management_internships_are_not_filtered_out(self):
        cfg = {
            'location_keywords':['dubai','abu dhabi','united arab emirates','uae'],
            'exclude_title_regex':r'(?i)(sales|business development|account executive|marketing|client service|customer success)',
            'exclude_senior_title_regex':r'(?i)\b(managing director|executive director|head of)\b',
            'include_title_regex':r'(?i)\b(internship|intern|analyst|graduate|investment|capital markets)\b',
            'include_finance_sales_title_regex':r'(?i)(?:sales\s*[,/&-]?\s*trading|(?:institutional|investment|asset management|fund|MEA)\s+sales|sales.{0,40}(?:intern|analyst))',
        }
        self.assertTrue(update_jobs.relevant({'title':'Sales, Trading and Structuring Off Cycle Internship Programme 2027 Dubai','location':'Dubai'},cfg))
        self.assertTrue(update_jobs.relevant({'title':'MEA Sales Internship Programme 2027 - Dubai','location':'Dubai'},cfg))
        self.assertTrue(update_jobs.relevant({'title':'Institutional Sales Analyst','location':'Abu Dhabi'},cfg))
        self.assertFalse(update_jobs.relevant({'title':'Business Development Manager','location':'Dubai'},cfg))
        self.assertFalse(update_jobs.relevant({'title':'Sales Executive','location':'Dubai'},cfg))
        self.assertFalse(update_jobs.relevant({'title':'Sales, Trading and Structuring Internship','location':'London'},cfg))


class WorkdayFallbackTests(unittest.TestCase):
    SOURCE={'company':'Citi','provider':'workday','host':'example.myworkdayjobs.com',
            'tenant':'example','site':'External','board':'External'}

    def test_scoped_query_deduplicates_and_explicitly_marks_partial(self):
        calls=[]
        def fetch(term,offset):
            calls.append((term,offset))
            if not term:return {'total':2500,'jobPostings':[{'externalPath':'/global'}]}
            if term=='Dubai':return {'total':1,'jobPostings':[{'title':'Credit Analyst','externalPath':'/job/dubai','locationsText':'Dubai'}]}
            if term=='United Arab Emirates':return {'total':1,'jobPostings':[{'title':'Credit Analyst','externalPath':'/job/dubai','locationsText':'Dubai'}]}
            return {'total':0,'jobPostings':[]}
        jobs,base,mode=update_jobs.fetch_workday(self.SOURCE,page_fetcher=fetch)
        self.assertEqual(mode,'partial')
        self.assertEqual([x['externalPath'] for x in jobs],['/job/dubai'])
        self.assertIn(('UAE',0),calls)

    def test_full_board_keeps_complete_coverage(self):
        def fetch(term,offset):
            self.assertEqual(term,'')
            return {'total':1,'jobPostings':[{'externalPath':'/single'}]}
        jobs,_,mode=update_jobs.fetch_workday(self.SOURCE,page_fetcher=fetch)
        self.assertEqual(mode,'complete')
        self.assertEqual(len(jobs),1)

    def test_failure_in_one_fallback_query_is_not_misreported_as_success(self):
        def fetch(term,offset):
            if not term:return {'total':2500,'jobPostings':[]}
            if term=='Abu Dhabi':raise OSError('network unavailable')
            return {'total':0,'jobPostings':[]}
        with self.assertRaisesRegex(ValueError,'fallback incomplete'):
            update_jobs.fetch_workday(self.SOURCE,page_fetcher=fetch)


class MultiBoardWorkdayTests(unittest.TestCase):
    def test_two_boards_do_not_archive_each_others_jobs(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);a=root/'j.json';b=root/'c.json'
            a.write_text(json.dumps({'meta':{},'jobs':[]}))
            feeds=[{'company':'MUFG','provider':'workday','host':'example.myworkdayjobs.com',
                    'tenant':'example','site':board,'board':board} for board in ('Experienced','EarlyCareers')]
            b.write_text(json.dumps({'feeds':feeds,'location_keywords':['dubai'],'include_title_regex':r'(?i)analyst'}))
            def workday(source):
                board=source['board']
                return [{'title':board+' Analyst','locationsText':'Dubai','externalPath':'/job/Analyst_123-WD'}], 'https://example.myworkdayjobs.com/wday/cxs/example/'+board,'complete'
            with patch.object(update_jobs,'fetch_workday',side_effect=workday), patch.object(update_jobs,'workday_details',return_value={}):
                result=update_jobs.update(a,b)
                ids={j['id'] for j in result['jobs']}
                result=update_jobs.update(a,b)
            self.assertEqual(len(ids),2)
            self.assertEqual({j['id'] for j in result['jobs']},ids)
            self.assertTrue(all(j['status']=='active' for j in result['jobs']))
            self.assertEqual(len({x['sourceKey'] for x in result['meta']['sources']}),2)
            def partial_failure(source):
                if source['board']=='EarlyCareers': raise OSError('rate limited')
                return [],'https://example.myworkdayjobs.com/wday/cxs/example/Experienced','complete'
            with patch.object(update_jobs,'fetch_workday',side_effect=partial_failure):
                result=update_jobs.update(a,b)
            status={j['title']:j['status'] for j in result['jobs']}
            self.assertEqual(status['EarlyCareers Analyst'],'active')
            self.assertEqual(status['Experienced Analyst'],'not_in_latest_feed')

    def test_rate_limit_does_not_launch_geographic_fallback(self):
        from urllib.error import HTTPError
        calls=[]
        def fetch(term,offset):
            calls.append(term)
            raise HTTPError('https://example.com',429,'Too Many Requests',{},None)
        with self.assertRaises(HTTPError):
            update_jobs.fetch_workday(WorkdayFallbackTests.SOURCE,page_fetcher=fetch)
        self.assertEqual(calls,[''])

    def test_seeded_workday_id_survives_repeated_scans(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);a=root/'j.json';b=root/'c.json'
            source={'company':'MUFG','provider':'workday','host':'example.myworkdayjobs.com',
                    'tenant':'example','site':'EarlyCareers','board':'EarlyCareers'}
            seed={'id':'manual-mufg','source':'curated','company':'MUFG','title':'Analyst',
                  'url':'https://example.myworkdayjobs.com/en-US/EarlyCareers/job/Analyst_123-WD','deadline':'2027-02-28',
                  'sourceKey':update_jobs.source_key(source)}
            a.write_text(json.dumps({'meta':{},'jobs':[seed]}))
            b.write_text(json.dumps({'feeds':[source],'location_keywords':['dubai'],'include_title_regex':r'(?i)analyst'}))
            response=([{'title':'Analyst','locationsText':'Dubai','externalPath':'/job/Analyst_123-WD'}],
                      'https://example.myworkdayjobs.com/wday/cxs/example/EarlyCareers','complete')
            with patch.object(update_jobs,'fetch_workday',return_value=response),patch.object(update_jobs,'workday_details',return_value={}):
                for _ in range(3):
                    result=update_jobs.update(a,b)
                    self.assertEqual(len(result['jobs']),1)
                    self.assertEqual(result['jobs'][0]['id'],'manual-mufg')
                    self.assertEqual(result['jobs'][0]['deadline'],'2027-02-28')

class RateLimitAndScheduleTests(unittest.TestCase):
    def test_priority_and_rotating_shards(self):
        feeds=[{'company':'MUFG','priority':'high'}]+[{'company':str(i),'priority':'standard'} for i in range(12)]
        groups=[update_jobs.selected_feeds(feeds,'slot'+str(i)) for i in range(4)]
        self.assertTrue(all(g[0]['company']=='MUFG' for g in groups))
        self.assertEqual(sorted(x['company'] for g in groups for x in g[1:]),sorted(str(i) for i in range(12)))

    def test_geographic_first_without_global_scan(self):
        source={**WorkdayFallbackTests.SOURCE,'prefer_geographic':True}
        calls=[]
        def fetch(term,offset):
            calls.append(term)
            return {'total':0,'jobPostings':[]}
        _,_,scope=update_jobs.fetch_workday(source,page_fetcher=fetch)
        self.assertEqual(scope,'partial')
        self.assertEqual(calls,['Dubai','Abu Dhabi','United Arab Emirates','UAE'])

    def test_429_not_retried_and_cooldown_recorded(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        from urllib.request import Request
        host='example.wd1.myworkdayjobs.com'
        req=Request('https://'+host+'/jobs')
        update_jobs.HOST_COOLDOWNS.clear()
        update_jobs.WORKDAY_THROTTLED_HOSTS.clear()
        update_jobs.WORKDAY_COOLDOWN_UNTIL=0
        with patch.object(update_jobs,'urlopen',side_effect=HTTPError(req.full_url,429,'Too Many Requests',{'Retry-After':'28800'},None)) as op:
            with self.assertRaises(HTTPError):update_jobs.request_json(req,10)
            with self.assertRaises(update_jobs.DeferredFeed):update_jobs.request_json(req,10)
            self.assertEqual(op.call_count,1)
        self.assertGreater(update_jobs.HOST_COOLDOWNS[host],update_jobs.time.time()+28790)
        update_jobs.HOST_COOLDOWNS.clear()

    def test_absolute_dates_only(self):
        self.assertEqual(update_jobs.exact_iso_day('2027-02-28'),'2027-02-28')
        self.assertEqual(update_jobs.exact_iso_day('2027-02-30','Posted 3 Days Ago'),'')
        self.assertEqual(update_jobs.exact_posting_date('Posted Today'),'')

class OracleRecruitingTests(unittest.TestCase):
    def test_oracle_scoped_listing_and_requisition_dedup(self):
        source={'company':'JPMorgan Chase','host':'example.fa.oraclecloud.com','site':'CX_1001','board':'CX_1001','provider':'oracle'}
        calls=[]
        def fetch(url):
            calls.append(url)
            return {'items':[{'TotalJobsCount':1,'requisitionList':[{'Id':'210123456','Title':'Finance Analyst','PrimaryLocation':'Dubai, United Arab Emirates','PostedDate':'2026-11-01'}]}]}
        result,warnings=update_jobs.oracle_requisitions(source,fetch)
        self.assertEqual(len(result),1)
        self.assertEqual(len(calls),3)
        self.assertEqual(warnings,[])
        self.assertIn('Dubai',update_jobs.oracle_locations(result[0]))

    def test_oracle_empty_schema_is_not_success(self):
        source={'host':'example.fa.oraclecloud.com','site':'CX_1001'}
        with self.assertRaises(OSError):
            update_jobs.oracle_requisitions(source,lambda _: {'items':[{'TotalJobsCount':0}]})

    def test_oracle_preserves_curated_id_and_explicit_dates(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);a=root/'j.json';b=root/'c.json'
            src={'company':'JPMorgan Chase','host':'example.fa.oraclecloud.com','site':'CX_1001','board':'CX_1001','provider':'oracle'}
            url='https://example.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1002/job/210123456'
            a.write_text(json.dumps({'meta':{},'jobs':[{'id':'seed-jpm','company':'JPMorgan Chase','url':url,'source':'curated','title':'Finance Analyst'}]}))
            b.write_text(json.dumps({'feeds':[src],'location_keywords':['dubai'],'include_title_regex':'(?i)analyst'}))
            records=[{'Id':'210123456','Title':'Finance Analyst','PrimaryLocation':'Dubai','PostedDate':'2026-11-01'}]
            with patch.object(update_jobs,'oracle_requisitions',return_value=(records,[])),patch.object(update_jobs,'oracle_details',return_value={'ExternalDescriptionStr':'Finance role. UAE nationals only.','ExternalPostedEndDate':'2027-02-28'}):
                result=update_jobs.update(a,b)
            self.assertEqual(len(result['jobs']),1)
            self.assertEqual(result['jobs'][0]['id'],'seed-jpm')
            self.assertEqual(result['jobs'][0]['deadline'],'2027-02-28')
            self.assertIn('UAE nationality required – ineligible without UAE citizenship',result['jobs'][0]['eligibilityFlags'])
            self.assertEqual(result['meta']['sources'][0]['status'],'partial')


class FastLaneTests(unittest.TestCase):
    def test_fast_lane_excludes_unapproved_and_workday(self):
        feeds=[{'company':'NAMAA','provider':'greenhouse','fast_priority':True}, {'company':'A','provider':'official_board','fast_priority':True}, {'company':'B','provider':'workday','fast_priority':True}, {'company':'C','provider':'greenhouse'}]
        self.assertEqual([f['company'] for f in update_jobs.selected_feeds(feeds,'fast')],['NAMAA','A'])
    def test_real_estate_analyst_retained(self):
        config={'location_keywords':['dubai'],'include_title_regex':r'(?i)\b(analyst|real estate|feasibility)\b','exclude_title_regex':r'(?i)sales'}
        self.assertTrue(update_jobs.relevant({'title':'Real Estate Analyst','location':'Dubai'},config))
        self.assertFalse(update_jobs.relevant({'title':'Real Estate Sales Agent','location':'Dubai'},config))


class RoleFirstScopeTests(unittest.TestCase):
    def test_scope_rejects_retail_and_keeps_finance(self):
        cfg={'location_keywords':['dubai'],'include_title_regex':r'(?i)\b(financial|finance|investment|real estate analyst|strategy)\b'}
        self.assertTrue(update_jobs.relevant({'title':'Real Estate Analyst','location':'Dubai'},cfg))
        self.assertTrue(update_jobs.relevant({'title':'Associate Finance','location':'Dubai'},cfg))
        self.assertFalse(update_jobs.relevant({'title':'Beauty Consultant','location':'Dubai'},cfg))
        self.assertFalse(update_jobs.relevant({'title':'HR Consultant','location':'Dubai'},cfg))


class NewPublicATSTests(unittest.TestCase):
    LEVER={'company':'Example Lever','provider':'lever','board':'example'}
    WORKABLE={'company':'Example Workable','provider':'workable','board':'example'}

    @staticmethod
    def lever(id='abc',title='Investment Analyst',loc='Dubai',**extra):
        return {'id':id,'text':title,'hostedUrl':'https://jobs.lever.co/example/'+id,
                'categories':{'location':loc,'allLocations':[loc],'commitment':'Intern'},
                'createdAt':1798340000000,'descriptionPlain':'Public job description',**extra}

    @staticmethod
    def workable(id='ABC123',title='Investment Analyst',loc=None,**extra):
        return {'shortcode':id,'title':title,'url':'https://apply.workable.com/example/j/'+id+'/',
                'location':loc if loc is not None else {'city':'Dubai','country_code':'AE'},
                'created_at':'2026-01-01T00:00:00Z', 'description':'<p>Public description</p>',**extra}

    def fixture(self,d,feeds,seeds=None):
        root=pathlib.Path(d);a=root/'j.json';b=root/'c.json'
        a.write_text(json.dumps({'meta':{},'jobs':seeds or []}))
        b.write_text(json.dumps({'feeds':feeds,'location_keywords':['dubai','united arab emirates','abu dhabi','uae'],
                                 'include_title_regex':r'(?i)\banalyst\b'}))
        return a,b

    def test_lever_paginates_and_never_infers_publication_from_created_at(self):
        from unittest.mock import patch
        from urllib.parse import urlparse,parse_qs
        calls=[]
        first=[self.lever('a',categories={'location':'London','allLocations':['London','Dubai'],'team':'Finance'}),
               self.lever('b',loc='London')]
        second=[self.lever('c',datePosted='2026-01-01T12:00:00Z',validThrough='2027-12-01')]
        def fetch(url):
            query=parse_qs(urlparse(url).query);calls.append(query)
            return first if query['skip']==['0'] else second
        with tempfile.TemporaryDirectory() as d, patch.object(update_jobs,'ATS_PAGE_SIZE',2):
            a,b=self.fixture(d,[self.LEVER])
            result=update_jobs.update(a,b,fetch)
        self.assertEqual([q['skip'] for q in calls],[['0'],['2']])
        self.assertEqual(len(result['jobs']),2)
        self.assertEqual(result['meta']['sources'][0]['status'],'ok')
        jobs={j['requisitionId']:j for j in result['jobs']}
        self.assertEqual(jobs['a']['publishedAt'],'')
        self.assertIn('Dubai',jobs['a']['location'])
        self.assertEqual(jobs['c']['publishedAt'],'2026-01-01')
        self.assertIn('publication',jobs['c']['publicationDateSource'])
        self.assertEqual(jobs['c']['deadline'],'2027-12-01')

    def test_lever_partial_repeat_no_absence_and_complete_removes(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            a,b=self.fixture(d,[self.LEVER])
            update_jobs.update(a,b,lambda url:[self.lever('a'),self.lever('b')])
            with patch.object(update_jobs,'ATS_PAGE_SIZE',1):
                result=update_jobs.update(a,b,lambda url:[self.lever('a')])
            self.assertEqual(result['meta']['sources'][0]['status'],'partial')
            self.assertTrue(all(j['status']=='active' for j in result['jobs']))
            result=update_jobs.update(a,b,lambda url:[self.lever('a')])
            self.assertEqual(result['meta']['sources'][0]['status'],'ok')
            self.assertEqual({j['requisitionId']:j['status'] for j in result['jobs']},{'a':'active','b':'not_in_latest_feed'})

    def test_workable_complete_public_list_geo_date_and_seed(self):
        seed={'id':'seed','company':'Example Workable','source':'curated','title':'Investment Analyst',
              'url':'https://apply.workable.com/j/ABC123/','firstSeen':'2026-01-02','publishedAt':'2026-01-01','publicationDateSource':'Official employer posting'}
        with tempfile.TemporaryDirectory() as d:
            a,b=self.fixture(d,[self.WORKABLE],[seed])
            result=update_jobs.update(a,b,lambda url:{'jobs':[self.workable(),
                self.workable('ABC124',loc={'city':'Abu Dhabi'},state='Abu Dhabi',published_on='2026-01-03'),
                self.workable('ABC125',loc={'city':'London','country_code':'GB'})]})
        self.assertEqual(len(result['jobs']),2)
        self.assertEqual(result['meta']['sources'][0]['status'],'ok')
        jobs={j['requisitionId']:j for j in result['jobs']}
        self.assertEqual(jobs['ABC123']['id'],'seed')
        self.assertEqual(jobs['ABC123']['firstSeenAt'],'2026-01-02')
        self.assertEqual(jobs['ABC123']['publishedAt'],'2026-01-01')
        self.assertEqual(jobs['ABC124']['publishedAt'],'2026-01-03')

    def test_workable_explicit_pagination_and_bad_schema_do_not_close(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=self.fixture(d,[self.WORKABLE])
            update_jobs.update(a,b,lambda u:{'jobs':[self.workable('ABC'),self.workable('DEF')]})
            doc=update_jobs.update(a,b,lambda u:{'jobs':[self.workable('ABC')],'total_count':2,'next':'/unverified'})
            self.assertEqual(doc['meta']['sources'][0]['status'],'partial')
            self.assertTrue(all(j['status']=='active' for j in doc['jobs']))
            doc=update_jobs.update(a,b,lambda u:{'message':'Blocked'})
            self.assertEqual(doc['meta']['sources'][0]['status'],'failed')
            self.assertTrue(all(j['status']=='active' for j in doc['jobs']))

    def test_403_429_defer_same_api_host_without_retry(self):
        from urllib.error import HTTPError
        for status in (403,429):
            with tempfile.TemporaryDirectory() as d:
                feeds=[self.WORKABLE,{**self.WORKABLE,'company':'Other','board':'other'}]
                a,b=self.fixture(d,feeds);calls=[]
                def fetch(url):
                    calls.append(url);raise HTTPError(url,status,'Unavailable',{},None)
                result=update_jobs.update(a,b,fetch)
                self.assertEqual(len(calls),1)
                self.assertEqual([x['status'] for x in result['meta']['sources']],['failed','deferred'])
                self.assertIn('www.workable.com',result['meta']['hostCooldowns'])

    def test_unverified_url_and_undocumented_dates(self):
        item=update_jobs.ats_normalize(self.workable(published_at='Posted 2 days ago'),self.WORKABLE)
        self.assertEqual(item['publishedAt'],'')
        self.assertIsNone(update_jobs.ats_normalize(self.workable(url='https://evil.example/job',job_state='draft'),self.WORKABLE))
        self.assertIsNone(update_jobs.ats_normalize(self.lever(hostedUrl='https://jobs.lever.co/wrong-company/abc'),self.LEVER))
        self.assertIsNone(update_jobs.ats_normalize(self.lever(hostedUrl='https://jobs.lever.co:xyz/example/abc'),self.LEVER))

    def test_icims_partial_and_no_closure(self):
        from unittest.mock import patch
        source={'company':'Example iCIMS','provider':'icims','board':'UAE listings','host':'careers-example.icims.com','url':'https://careers-example.icims.com/jobs/search'}
        public={'url':'https://careers-example.icims.com/jobs/123/finance-analyst/job','title':'Finance Analyst','location':'Dubai',
                'description':'','publishedAt':'2026-01-01','deadline':''}
        with tempfile.TemporaryDirectory() as d:
            a,b=self.fixture(d,[source])
            with patch.object(update_jobs.official_boards,'collect',return_value=[public]):
                result=update_jobs.update(a,b)
            self.assertEqual(result['meta']['sources'][0]['status'],'partial')
            self.assertEqual(result['jobs'][0]['source'],'icims')
            with patch.object(update_jobs.official_boards,'collect',return_value=[]):
                result=update_jobs.update(a,b)
            self.assertEqual(result['jobs'][0]['status'],'active')

    def test_fast_provider_allowlist_and_default_host_key(self):
        feeds=[{**self.LEVER,'fast_priority':True},{**self.WORKABLE,'fast_priority':True},
               {'company':'i','provider':'icims','fast_priority':True},self.WORKABLE]
        self.assertEqual(update_jobs.selected_feeds(feeds,'fast'),feeds[:2])
        self.assertIn('api.lever.co',update_jobs.source_key(self.LEVER))
        self.assertIn('www.workable.com',update_jobs.source_key(self.WORKABLE))

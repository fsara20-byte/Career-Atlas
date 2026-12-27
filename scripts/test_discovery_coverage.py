#!/usr/bin/env python3
"""Offline regression tests for employer discovery and coverage reporting."""
from datetime import datetime, timezone, timedelta
from unittest import TestCase, main
from unittest.mock import patch
import discover_all_employers as d
import audit_coverage as a

ORIGIN='https://example.com/careers'
COMPANY={'name':'Employer','url':ORIGIN}
class DiscoveryTests(TestCase):
    def test_allowlist_and_tenant(self):
        self.assertEqual(d.norm('http://example.com'),'')
        self.assertEqual(d.norm('https://example.com:443/careers?utm_source=x&page=2#jobs'),ORIGIN+'?page=2')
        self.assertFalse(d.allowed('https://fake.example.net/jobs',ORIGIN))
        self.assertTrue(d.allowed('https://careers.example.com/jobs',ORIGIN))
        self.assertTrue(d.allowed('https://jobs.lever.co/employer',ORIGIN))
        self.assertFalse(d.linked_allowed('https://jobs.lever.co/other','https://jobs.lever.co/employer',ORIGIN))
        self.assertEqual(d.public_feed('https://jobs.lever.co/employer')[1],'https://api.lever.co/v0/postings/employer?mode=json')
        self.assertTrue(d.linked_allowed('https://api.lever.co/v0/postings/employer?mode=json','https://jobs.lever.co/employer',ORIGIN))

    def test_official_link_and_provider_feed_are_candidates_only(self):
        html='<a href="https://jobs.lever.co/employer">Search jobs</a><a href="https://thirdparty.com/jobs">Jobs</a><link rel="next" href="/careers?page=2">'
        api='[{"id":"1","text":"Analyst","categories":{"location":"Dubai"},"hostedUrl":"https://jobs.lever.co/employer/1"}]'
        def fake_fetch(u,origin,accept_json=False):
            return (api if accept_json else html,u,False)
        with patch.object(d,'fetch',side_effect=fake_fetch):
            r=d.check(COMPANY)
        self.assertEqual(r['status'],'structured_jobs_found')
        self.assertEqual(r['jobs'][0]['status'],'needs_verification')
        self.assertLessEqual(r['pagesAttempted'],d.MAX_PAGES)
        self.assertIsNone(r['matchingJobs'])
        self.assertFalse(r['completeVacancyScan'])
        self.assertFalse(any('thirdparty' in x['url'] for x in r['routes']))
        self.assertIsNotNone(r['lastSuccessAt'])

    def test_configured_provider_api_not_duplicated(self):
        page='<a href="https://jobs.lever.co/employer">Jobs</a>'
        def fake_fetch(u,origin,accept_json=False):
            self.assertFalse(accept_json)
            return page,u,False
        with patch.object(d,'fetch',side_effect=fake_fetch):
            r=d.check(COMPANY,configured=[{'provider':'lever','board':'employer'}])
        self.assertTrue(any(x['evidence']=='configured_provider_feed' for x in r['routes']))
        self.assertIsNone(r['matchingJobs'])

    def test_homepage_failure_retains_previous_success(self):
        old={'lastSuccessAt':'2026-12-26T08:00:00Z','fingerprint':'old'}
        with patch.object(d,'fetch',return_value=('<html>Career homepage</html>',ORIGIN,False)):
            r=d.check(COMPANY,old)
        self.assertEqual(r['status'],'page_reachable_no_verified_feed')
        self.assertEqual(r['lastSuccessAt'],old['lastSuccessAt'])
        self.assertIsNone(r['matchingJobs'])
        self.assertTrue(r['retryRecommended'])
        with patch.object(d,'fetch',side_effect=d.Blocked('robots_blocked','Disallowed')):
            r=d.check(COMPANY,old)
        self.assertEqual(r['status'],'robots_blocked')
        self.assertEqual(r['lastSuccessAt'],old['lastSuccessAt'])
        self.assertEqual(r['fingerprint'],'old')
        self.assertIsNone(r['changed'])
        self.assertIsNone(r['matchingJobs'])

    def test_structured_links_and_pagination(self):
        parser=d.Links();parser.feed('<script type="application/ld+json">{"@type":"ItemList","itemListElement":[{"@type":"ListItem","url":"/jobs/123456"}]}</script><link rel="next" href="?page=2">')
        routes=dict(d.route_links(parser,ORIGIN,ORIGIN))
        self.assertEqual(routes['https://example.com/jobs/123456'],'structured_link')
        self.assertEqual(routes[ORIGIN+'?page=2'],'pagination')

    def test_robots_and_redirect_block_without_request(self):
        from urllib.robotparser import RobotFileParser
        rp=RobotFileParser();rp.parse(['User-agent: *','Disallow: /careers'])
        with patch.object(d,'robot_policy',return_value=rp),patch.object(d,'raw_fetch') as f:
            with self.assertRaises(d.Blocked):d.fetch(ORIGIN,ORIGIN)
            f.assert_not_called()
        with patch.object(d,'robot_policy',return_value=True),patch.object(d,'raw_fetch',return_value=(b'','','https://thirdparty.com/jobs',False)) as f:
            with self.assertRaises(d.Blocked):d.fetch(ORIGIN,ORIGIN)
            self.assertEqual(f.call_count,1)

class AuditTests(TestCase):
    def test_failed_and_unattempted_separate(self):
        now=datetime(2026,12,28,tzinfo=timezone.utc)
        discovery={'results':[{'company':'Employer','careersUrl':ORIGIN,'lastAttemptAt':now.isoformat(),'status':'fetch_failed','error':'timeout'}]}
        companies=[COMPANY,{'name':'Unscanned','url':'https://other.com/'}]
        result=a.audit(companies,{'feeds':[]},{'meta':{}},discovery,lambda f:f['board'],now)
        self.assertEqual(result['employersAttempted'],1)
        self.assertEqual(result['employersAttempted24h'],1)
        self.assertEqual(result['employersWithoutAttempt'],1)
        self.assertEqual(result['rows'][0]['monitoringStatus'],'not_configured')
        self.assertIsNone(result['rows'][0]['matchingJobs'])
        self.assertEqual(result['rows'][0]['coverageState'],'retry_needed')
        self.assertEqual(result['rows'][1]['coverageState'],'awaiting_first_scan')
        self.assertEqual(len(result['followUpQueue']),2)

    def test_feed_partial_and_stale_never_zero(self):
        now=datetime(2026,12,28,tzinfo=timezone.utc)
        f={'company':'Employer','provider':'test','board':'A'}
        def audit(status,ts):
            row={'company':'Employer','sourceKey':'A','status':status,'checkedAt':ts,'lastSuccessAt':ts,'count':0}
            return a.audit([COMPANY],{'feeds':[f]},{'meta':{'sources':[row]}},{},lambda f:f['board'],now)['rows'][0]
        partial=audit('partial',now.isoformat())
        self.assertEqual(partial['monitoringStatus'],'partial_feed')
        self.assertIsNone(partial['matchingJobs'])
        stale=audit('ok',(now-timedelta(days=4)).isoformat())
        self.assertEqual(stale['coverageState'],'stale')
        self.assertIsNone(stale['matchingJobs'])
        verified=audit('ok',now.isoformat())
        self.assertEqual(verified['coverageState'],'verified')
        self.assertEqual(verified['matchingJobs'],0)

if __name__=='__main__':main()

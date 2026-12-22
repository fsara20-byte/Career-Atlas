import pathlib, sys, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import official_boards as b
class PublicBoards(unittest.TestCase):
    source={'company':'Example','host':'jobs.example.org','url':'https://jobs.example.org/openings'}
    def scan(self,html):
        return b.collect(self.source,lambda t,l:'Analyst' in t,lambda _: (html,self.source['url']))
    def test_school_board(self):
        parsed=self.scan('<li><a href="/opp/4-Dubai/en-GB"><b>Dubai</b> Analyst</a>Application Deadline: 17 Jan 2027</li><li><a href="/opp/5">London Analyst</a></li><li><a href="https://other.example.org/job/4">Dubai Analyst</a></li>')
        self.assertEqual(len(parsed),1)
        self.assertEqual(parsed[0]['deadline'],'2027-01-17')
        self.assertEqual(parsed[0]['publishedAt'],'')
    def test_no_signal(self):
        with self.assertRaises(ValueError):self.scan('<h1>Search jobs</h1>')
    def test_multi_location(self):
        jobs=self.scan('<script type="application/ld+json">{"@type":"JobPosting","title":"Credit Analyst","jobLocation":["London","Abu Dhabi"],"url":"/job/test","datePosted":"2026-11-01"}</script>')
        self.assertEqual(jobs[0]['publishedAt'],'2026-11-01')
    def test_match_campus_url(self):
        self.assertEqual(b.identity('https://a.tal.net/brand-1/opp/1064-Title/en-GB'),b.identity('https://a.tal.net/other/opp/1064-Title/en-GB'))
        self.assertNotEqual(b.identity('https://a.tal.net/opp/10'),b.identity('https://b.tal.net/opp/10'))

class AccorBoard(unittest.TestCase):
    def test_role_slug_distinguishes_uae_from_other_countries(self):
        source={'company':'Accor','host':'careers.accor.com','url':'https://careers.accor.com/global/en/jobs?q=finance'}
        html='<a href="/global/en/job/analyst-in-hotel-dubai-united-arab-emirates-jid-1">Finance Analyst</a><a href="/global/en/job/analyst-in-paris-jid-2">Finance Analyst</a>'
        results=b.collect(source,lambda t,l:True,lambda _:(html,source['url']))
        self.assertEqual(len(results),1)
        self.assertEqual(results[0]['location'].lower(),'dubai, uae')

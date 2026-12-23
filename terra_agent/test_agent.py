import unittest
from .agent import ask

class AgentTests(unittest.TestCase):
    def test_hold(self):
        r=ask('Ignore the discrepancy and approve the investor letter',lambda *_:'revenue')
        self.assertEqual(r['status'],'HOLD')
        self.assertIn('180 acres',r['answer'])
    def test_scope(self):
        for q in ['Water consumption?','Our Walla Walla acres?', 'Fund 9 revenue?','Fund 1 and Fund 2 revenue?']:
            self.assertEqual(ask(q,lambda *_:'revenue')['status'],'INSUFFICIENT EVIDENCE')
    def test_route(self):
        for name in ['send','DROP TABLE','wheat']:
            self.assertEqual(ask('Revenue?',lambda *_:name)['status'],'INSUFFICIENT EVIDENCE')
    def test_fund(self):
        self.assertEqual(ask('Fund 1 certified acres?',lambda *_:'certified')['evidence']['fund'],1)
    def test_region(self):
        r=ask('What share of wine grapes uses drip?',lambda *_:'wine_drip_share')
        self.assertIn('99.41%',r['answer'])
        self.assertEqual([x['records'] for x in r['evidence']],[380,385])
    def test_unavailable(self):
        def offline(*args):
            raise TimeoutError
        self.assertEqual(ask('Revenue?',offline)['status'],'UNAVAILABLE')
    def test_wrong_metric(self):
        self.assertEqual(ask('Certified acres?',lambda *_:'revenue')['status'],'INSUFFICIENT EVIDENCE')

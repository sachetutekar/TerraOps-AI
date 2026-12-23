import unittest
from regional import summarize, field_by_id
from warehouse import get_metric, reconcile


class AtlasTests(unittest.TestCase):
    def test_totals(self):
        all_rows = summarize()
        self.assertEqual(all_rows['records'], 8785)
        self.assertEqual(all_rows['mapped_acres'], 596889.71)
        self.assertEqual(summarize(survey_year=2025)['records'], 3026)

    def test_aggregates(self):
        self.assertEqual(summarize('Grape, Wine')['records'], 385)
        self.assertEqual(summarize('Grape, Wine', 'Drip')['records'], 378)
        self.assertEqual(summarize('Grape, Wine', 'Drip', include_mixed=True)['records'], 380)

    def test_scope(self):
        self.assertEqual(get_metric('acres')['value'], 18000)
        self.assertEqual(reconcile()['difference'], 180)
        self.assertNotIn('fund', field_by_id(201811))
        self.assertEqual(field_by_id(201811)['crop'], 'Apple')
        self.assertEqual(field_by_id(-1)['status'], 'NO MATCH')

    def test_misses(self):
        self.assertIsNone(summarize('No such land use')['mapped_acres'])
        with self.assertRaises(ValueError):
            summarize(survey_year=2026)
        with self.assertRaises(ValueError):
            summarize(irrigation='Drip/Sprinkler', include_mixed=True)

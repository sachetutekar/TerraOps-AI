import unittest
from warehouse import load, get_metric, reconcile


class WarehouseTests(unittest.TestCase):
    def test_organic(self):
        self.assertEqual(get_metric('certified')['value'], 8270)
        self.assertEqual(get_metric('acres')['value'], 18000)
        self.assertEqual(get_metric('farms')['value'], 9)

    def test_discrepancy(self):
        self.assertEqual(reconcile()['reported'], 8450)
        self.assertEqual(reconcile()['difference'], 180)
        self.assertEqual(reconcile()['status'], 'HOLD')

    def test_scope(self):
        self.assertEqual(get_metric('certified', 2)['value'], 3150)
        self.assertEqual(get_metric('revenue', 3)['value'], 1990000)

    def test_q3(self):
        self.assertEqual(get_metric('revenue')['value'], 6740000)
        self.assertEqual(get_metric('noi')['value'], 2821000)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            get_metric('forecast')
        with self.assertRaises(ValueError):
            get_metric('revenue', 7)

    def test_rollups(self):
        scopes = load()['scopes']
        for metric in ['acres', 'farms', 'certified', 'transition']:
            self.assertEqual(scopes['0'][metric], sum(scopes[str(i)][metric] for i in (1, 2, 3)))
        for period in range(9):
            for metric in ['revenue', 'expenses', 'noi']:
                self.assertEqual(scopes['0']['monthly'][period][metric],
                                 sum(scopes[str(i)]['monthly'][period][metric] for i in (1, 2, 3)))

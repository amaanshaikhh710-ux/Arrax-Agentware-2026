import unittest
from main import KillManager

class TestKillManager(unittest.TestCase):
    def setUp(self):
        self.mgr = KillManager()

    def test_registration(self):
        rec = self.mgr.register_kill('alpha', 10.5, ['v1'])
        self.assertEqual(rec['id'], 1)
        self.assertEqual(rec['status'], 'ACTIVE')
        self.assertEqual(len(self.mgr.records), 1)

    def test_empty_validation(self):
        with self.assertRaises(ValueError):
            self.mgr.register_kill('')

    def test_aggregate_and_search(self):
        self.mgr.register_kill('sensor_a', 20.0)
        self.mgr.register_kill('sensor_b', 30.0)
        found = self.mgr.find_by_name('sensor')
        self.assertEqual(len(found), 2)
        agg = self.mgr.compute_aggregate()
        self.assertEqual(agg['count'], 2)
        self.assertEqual(agg['sum_value'], 50.0)

if __name__ == "__main__":
    unittest.main()

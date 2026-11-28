import unittest
from main import calculate_metrics, evaluate_dataset

class TestMetrics(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(calculate_metrics([])['count'], 0)

    def test_values(self):
        res = calculate_metrics([10, 20, 30])
        self.assertEqual(res['total'], 60)
        self.assertEqual(res['avg'], 20.0)

    def test_evaluation(self):
        res = evaluate_dataset([50, 100])
        self.assertEqual(res['status'], 'Optimal')

if __name__ == "__main__":
    unittest.main()

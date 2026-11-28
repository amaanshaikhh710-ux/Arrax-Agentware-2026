import unittest
from main import check_password_strength, calculate_entropy

class TestPasswordChecker(unittest.TestCase):
    def test_empty_password(self):
        res = check_password_strength('')
        self.assertEqual(res['score'], 0)
        self.assertEqual(res['strength'], 'Empty')

    def test_weak_password(self):
        res = check_password_strength('abc')
        self.assertLess(res['score'], 50)
        self.assertEqual(res['strength'], 'Weak')

    def test_strong_password(self):
        res = check_password_strength('Arrax#2026Safe')
        self.assertEqual(res['score'], 100)
        self.assertEqual(res['strength'], 'Very Strong')
        self.assertGreater(res['entropy'], 50.0)

if __name__ == "__main__":
    unittest.main()

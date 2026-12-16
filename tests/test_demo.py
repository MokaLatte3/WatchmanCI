import unittest

class TestDemo(unittest.TestCase):
    def test_demo_failure(self):
        self.assertEqual(1, 2)
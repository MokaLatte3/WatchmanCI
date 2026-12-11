import unittest


class DemoFail(unittest.TestCase):
    def test_fails(self):
        self.assertEqual(1, 2)
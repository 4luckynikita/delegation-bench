import unittest
from quotes import Desk


class Quotes(unittest.TestCase):
    def test_quote(self):
        result = Desk().request("first", "west", lambda route: (300, 4))
        self.assertEqual((result.quote, result.spent), (300, 4))


if __name__ == "__main__":
    unittest.main()

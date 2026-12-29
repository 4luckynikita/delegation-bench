import unittest
from samples import delivery, row
from service.feed import page
from service.intake import replay
from service.ledger import Ledger


class Checks(unittest.TestCase):
    def test_retry(self):
        desk = Ledger()
        event = delivery("r1", "blue", "2", "p", 1, 7)
        self.assertEqual(replay(desk, [event, event]), 1)
        self.assertEqual(desk.read("blue", "2"), (7, 1))

    def test_resume(self):
        rows = [row("east", "a", 2), row("east", "c", 4)]
        self.assertEqual(page(rows, "east", (2, "a"), 1), rows[1:])


if __name__ == "__main__":
    unittest.main()

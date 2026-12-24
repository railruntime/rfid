# SPDX-License-Identifier: GPL-3.0-only
import unittest
import uuid
from simulate import passage


class PassageTest(unittest.TestCase):
    def test_passage(self):
        event = passage("reader-1", "west-yard", ["00a1", "B202", "ffff"], [2], 2)
        self.assertEqual(event["reads"], ["00A1", "00A1", "FFFF", "FFFF"])
        self.assertEqual(uuid.UUID(event["passageId"]).version, 4)
        self.assertRegex(event["observedAt"], r"T\d\d:\d\d:\d\d\.\d{3}Z$")
        self.assertNotEqual(event["passageId"], passage("reader-1", "west-yard", [])["passageId"])

    def test_empty_window(self):
        self.assertEqual(passage("r", "c", ["01"], [1])["reads"], [])

    def test_invalid(self):
        for args in [("", "c", []), ("r", "bad id", []), ("r", "c", ["A"]),
                     ("r", "c", ["zz"]), ("r", "c", ["ff"], [2]),
                     ("r", "c", ["ff", "00"], [], 65), ("r", "c", [], [], 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                passage(*args)

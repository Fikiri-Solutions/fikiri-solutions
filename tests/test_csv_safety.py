#!/usr/bin/env python3
"""CSV exports must not hand spreadsheet formulas to Excel or Sheets."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.csv_safety import csv_safe_cell


class TestCsvSafeCell(unittest.TestCase):
    def test_prefixes_formula_starts(self):
        for value in ("=1+1", "+SUM(A1)", "-2+3", "@cmd", "\t=1", "\r=1"):
            self.assertEqual(csv_safe_cell(value), "'" + value)

    def test_leaves_plain_text_and_non_strings(self):
        self.assertEqual(csv_safe_cell("Jane Smith"), "Jane Smith")
        self.assertEqual(csv_safe_cell("jane@example.com"), "jane@example.com")
        self.assertEqual(csv_safe_cell(""), "")
        self.assertEqual(csv_safe_cell(-5), -5)
        self.assertIsNone(csv_safe_cell(None))


if __name__ == "__main__":
    unittest.main()

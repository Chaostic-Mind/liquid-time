import unittest

from liquid_time.analyzer import Analyzer
from liquid_time.models import Record, Series


class AnalyzerTests(unittest.TestCase):
    def setUp(self):
        self.series = Series(name="Test")
        self.series.addRecord(Record(index=1, label="A", comment="", durationMs=100))
        self.series.addRecord(Record(index=2, label="A", comment="", durationMs=200))
        self.series.addRecord(Record(index=3, label="B", comment="", durationMs=300))
        self.analyzer = Analyzer()

    def test_statistics(self):
        result = self.analyzer.calculateStatistics(self.series)
        self.assertEqual(result["count"], 3)
        self.assertAlmostEqual(result["averageMs"], 200)
        self.assertEqual(result["minMs"], 100)
        self.assertEqual(result["maxMs"], 300)

    def test_filter_and_group_by_label(self):
        self.assertEqual(len(self.analyzer.filterByLabel(self.series, "a")), 2)
        groups = self.analyzer.groupByLabel(self.series)
        self.assertEqual(set(groups), {"A", "B"})
        self.assertEqual(len(groups["A"]), 2)

    def test_empty_series_statistics(self):
        result = self.analyzer.calculateStatistics(Series(name="Empty"))
        self.assertEqual(result, {
            "count": 0, "averageMs": None, "minMs": None, "maxMs": None
        })

    def test_compare(self):
        second = Series(name="Second")
        second.addRecord(Record(index=1, label="A", comment="", durationMs=250))
        result = self.analyzer.compare(self.series, second)
        self.assertAlmostEqual(result["averageDifferenceMs"], 50)


if __name__ == "__main__":
    unittest.main()

import csv
import tempfile
import unittest
from pathlib import Path

from liquid_time.models import Profile, Record, Series
from liquid_time.storage import Storage


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.profile = Profile(name="Тестовий профіль", conditions="Умови", normative="Норма")
        series = Series(name="Спринт")
        series.addRecord(Record(index=1, label="SPRINT", comment="Перший", durationMs=1234))
        self.profile.addSeries(series)
        self.storage = Storage()

    def test_json_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profile.json"
            self.storage.saveJSON(self.profile, path)
            loaded = self.storage.loadJSON(path)
            self.assertEqual(loaded.name, self.profile.name)
            self.assertEqual(loaded.series[0].records[0].durationMs, 1234)
            self.assertEqual(loaded.series[0].records[0].comment, "Перший")

    def test_csv_export(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "series.csv"
            self.storage.exportCSV(self.profile.series[0], path)
            with path.open("r", encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["durationMs"], "1234")
            self.assertEqual(rows[0]["label"], "SPRINT")


if __name__ == "__main__":
    unittest.main()

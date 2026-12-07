import time
import unittest

from liquid_time.recorder import Recorder


class RecorderTests(unittest.TestCase):
    def test_start_stop_and_create_record(self):
        recorder = Recorder()
        recorder.startMeasurement()
        time.sleep(0.01)
        duration = recorder.stopMeasurement()
        record = recorder.createRecord(duration, 1, "TEST", "timer test")

        self.assertGreaterEqual(record.durationMs, 1)
        self.assertEqual(record.index, 1)
        self.assertEqual(record.label, "TEST")
        self.assertIsNotNone(record.recordedAt.tzinfo)
        self.assertFalse(recorder.isRunning)

    def test_start_twice_is_rejected(self):
        recorder = Recorder()
        recorder.startMeasurement()
        with self.assertRaises(RuntimeError):
            recorder.startMeasurement()
        recorder.stopMeasurement()

    def test_stop_without_start_is_rejected(self):
        recorder = Recorder()
        with self.assertRaises(RuntimeError):
            recorder.stopMeasurement()


if __name__ == "__main__":
    unittest.main()

"""Monotonic timer and Record factory."""

from __future__ import annotations

from datetime import datetime, timezone
from time import perf_counter_ns

from .models import Record


class Recorder:
    def __init__(self) -> None:
        self._startedAt: int | None = None
        self._lastRecordedAt: datetime | None = None

    @property
    def isRunning(self) -> bool:
        return self._startedAt is not None

    def startMeasurement(self) -> None:
        if self.isRunning:
            raise RuntimeError("A measurement is already running.")
        self._startedAt = perf_counter_ns()
        self._lastRecordedAt = None

    def stopMeasurement(self) -> int:
        if self._startedAt is None:
            raise RuntimeError("There is no active measurement to stop.")

        stoppedAt = perf_counter_ns()
        self._lastRecordedAt = datetime.now(timezone.utc)
        elapsedNs = stoppedAt - self._startedAt
        self._startedAt = None
        # Convert nanoseconds to milliseconds, rounded to the nearest millisecond.
        return int((elapsedNs + 500_000) // 1_000_000)

    def createRecord(
        self,
        durationMs: int,
        index: int,
        label: str,
        comment: str,
    ) -> Record:
        record = Record(
            index=index,
            label=label,
            comment=comment,
            durationMs=durationMs,
            recordedAt=self._lastRecordedAt or datetime.now(timezone.utc),
        )
        self._lastRecordedAt = None
        return record

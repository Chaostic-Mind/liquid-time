"""Straightforward statistics and series comparison."""

from __future__ import annotations

from .models import Record, Series


class Analyzer:
    def filterByLabel(self, series: Series, label: str) -> list[Record]:
        target = label.strip().casefold()
        return [record for record in series.getRecords() if record.label.casefold() == target]

    def groupByLabel(self, series: Series) -> dict[str, list[Record]]:
        groups: dict[str, list[Record]] = {}
        for record in series.getRecords():
            groups.setdefault(record.label, []).append(record)
        return groups

    def calculateStatistics(self, series: Series) -> dict[str, int | float | None]:
        durations = [record.durationMs for record in series.getRecords()]
        return self._calculateStatistics(durations)

    def compare(self, seriesA: Series, seriesB: Series) -> dict:
        statisticsA = self.calculateStatistics(seriesA)
        statisticsB = self.calculateStatistics(seriesB)
        averageA = statisticsA["averageMs"]
        averageB = statisticsB["averageMs"]

        difference = None
        if averageA is not None and averageB is not None:
            # Positive value means Series B took longer on average than Series A.
            difference = averageB - averageA

        return {
            "seriesA": {"name": seriesA.name, "statistics": statisticsA},
            "seriesB": {"name": seriesB.name, "statistics": statisticsB},
            "averageDifferenceMs": difference,
        }

    @staticmethod
    def _calculateStatistics(durations: list[int]) -> dict[str, int | float | None]:
        if not durations:
            return {"count": 0, "averageMs": None, "minMs": None, "maxMs": None}

        total = sum(durations)
        return {
            "count": len(durations),
            "averageMs": total / len(durations),
            "minMs": min(durations),
            "maxMs": max(durations),
        }

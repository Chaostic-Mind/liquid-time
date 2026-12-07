"""Domain entities used by LIQUID TIME."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


def _new_id() -> str:
    return str(uuid4())


def _parse_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    # Older or manually edited files may contain a naive timestamp.
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


@dataclass
class Record:
    """One measured time interval."""

    index: int
    label: str
    comment: str
    durationMs: int
    recordedAt: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if self.index < 1:
            raise ValueError("Record index must be a positive integer.")
        if self.durationMs < 0:
            raise ValueError("Record duration cannot be negative.")
        self.label = self.label.strip()
        self.comment = self.comment.strip()
        if not self.label:
            raise ValueError("Record label cannot be empty.")

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "label": self.label,
            "comment": self.comment,
            "durationMs": self.durationMs,
            "recordedAt": self.recordedAt.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> Record:
        return cls(
            index=int(data["index"]),
            label=str(data["label"]),
            comment=str(data.get("comment", "")),
            durationMs=int(data["durationMs"]),
            recordedAt=_parse_datetime(data["recordedAt"]),
        )


@dataclass
class Series:
    """A named collection of records belonging to a Profile."""

    name: str
    id: str = field(default_factory=_new_id)
    createdAt: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    records: list[Record] = field(default_factory=list)

    def addRecord(self, record: Record) -> None:
        if any(existing.index == record.index for existing in self.records):
            raise ValueError(f"Record index {record.index} already exists in this series.")
        self.records.append(record)

    def removeRecord(self, recordIndex: int) -> bool:
        """Remove a record by its unique index; return whether it existed."""
        for position, record in enumerate(self.records):
            if record.index == recordIndex:
                del self.records[position]
                return True
        return False

    def getRecords(self) -> list[Record]:
        return list(self.records)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "createdAt": self.createdAt.isoformat(),
            "records": [record.to_dict() for record in self.records],
        }

    @classmethod
    def from_dict(cls, data: dict) -> Series:
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            createdAt=_parse_datetime(data["createdAt"]),
            records=[Record.from_dict(item) for item in data.get("records", [])],
        )


@dataclass
class Profile:
    """Measurement context, optional normative information and its series."""

    name: str
    conditions: str = ""
    normative: str = ""
    id: str = field(default_factory=_new_id)
    series: list[Series] = field(default_factory=list)

    def addSeries(self, series: Series) -> None:
        if any(existing.id == series.id for existing in self.series):
            raise ValueError(f"Series with id {series.id} already exists in this profile.")
        self.series.append(series)

    def removeSeries(self, seriesId: str) -> bool:
        for position, series in enumerate(self.series):
            if series.id == seriesId:
                del self.series[position]
                return True
        return False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "conditions": self.conditions,
            "normative": self.normative,
            "series": [series.to_dict() for series in self.series],
        }

    @classmethod
    def from_dict(cls, data: dict) -> Profile:
        profile = cls(
            id=str(data["id"]),
            name=str(data["name"]),
            conditions=str(data.get("conditions", "")),
            normative=str(data.get("normative", "")),
        )
        for item in data.get("series", []):
            profile.addSeries(Series.from_dict(item))
        return profile

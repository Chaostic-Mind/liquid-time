"""JSON persistence and CSV export using the Python standard library."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import Profile, Series


class Storage:
    FORMAT_VERSION = 1

    def saveJSON(self, profile: Profile, path: str | Path) -> None:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "formatVersion": self.FORMAT_VERSION,
            "profile": profile.to_dict(),
        }
        with destination.open("w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)
            file.write("\n")

    def loadJSON(self, path: str | Path) -> Profile:
        source = Path(path)
        with source.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        version = payload.get("formatVersion")
        if version != self.FORMAT_VERSION:
            raise ValueError(f"Unsupported JSON format version: {version!r}.")
        if "profile" not in payload:
            raise ValueError("JSON file does not contain a profile.")
        return Profile.from_dict(payload["profile"])

    def exportCSV(self, series: Series, path: str | Path) -> None:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = ["index", "label", "comment", "durationMs", "recordedAt"]

        with destination.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for record in series.getRecords():
                writer.writerow(record.to_dict())

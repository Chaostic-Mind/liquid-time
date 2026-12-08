"""Small console interface coordinating LIQUID TIME components."""

from __future__ import annotations

import re
from pathlib import Path

from .analyzer import Analyzer
from .models import Profile, Series
from .recorder import Recorder
from .storage import Storage


class UIController:
    def __init__(self) -> None:
        self.recorder = Recorder()
        self.analyzer = Analyzer()
        self.storage = Storage()
        self.activeProfile: Profile | None = None
        self.activeSeries: Series | None = None
        self.activeProfilePath: Path | None = None

    def run(self) -> None:
        print("\n=== LIQUID TIME ===")
        while True:
            self._showMenu()
            choice = input("Оберіть дію: ").strip()
            try:
                if choice == "1":
                    self.createProfile()
                elif choice == "2":
                    self.loadProfile()
                elif choice == "3":
                    self.createSeries()
                elif choice == "4":
                    self.selectSeries()
                elif choice == "5":
                    self.startMeasurement()
                elif choice == "6":
                    self.stopMeasurement()
                elif choice == "7":
                    self.showStatistics()
                elif choice == "8":
                    self.compareSeries()
                elif choice == "9":
                    self.saveData()
                elif choice == "10":
                    self.exportCSV()
                elif choice == "0":
                    if self.recorder.isRunning:
                        print("Спочатку зупиніть активне вимірювання.")
                        continue
                    print("Роботу LIQUID TIME завершено.")
                    return
                else:
                    print("Невідома команда.")
            except (ValueError, OSError, RuntimeError, KeyError) as error:
                print(f"Помилка: {error}")

    @staticmethod
    def _showMenu() -> None:
        print(
            "\n1. Створити Profile\n"
            "2. Завантажити Profile з JSON\n"
            "3. Створити Series\n"
            "4. Вибрати Series\n"
            "5. Запустити вимірювання\n"
            "6. Зупинити вимірювання та створити Record\n"
            "7. Переглянути статистику\n"
            "8. Порівняти дві Series\n"
            "9. Зберегти Profile у JSON\n"
            "10. Експортувати активну Series у CSV\n"
            "0. Вихід"
        )

    def createProfile(self) -> None:
        name = self._readRequired("Назва Profile: ")
        conditions = input("Умови (можна залишити порожніми): ").strip()
        normative = input("Норматив (можна залишити порожнім): ").strip()
        self.activeProfile = Profile(name=name, conditions=conditions, normative=normative)
        self.activeSeries = None
        self.activeProfilePath = Path("data") / f"profile_{self.activeProfile.id}.json"
        self.saveData()
        print(f"Створено Profile: {name}")

    def loadProfile(self) -> None:
        path = Path(self._readRequired("Шлях до JSON-файлу: ")).expanduser()
        profile = self.storage.loadJSON(path)
        self.activeProfile = profile
        self.activeProfilePath = path
        self.activeSeries = None
        print(f"Завантажено Profile: {profile.name} ({len(profile.series)} серій)")

    def createSeries(self) -> None:
        profile = self._requireProfile()
        name = self._readRequired("Назва Series: ")
        series = Series(name=name)
        profile.addSeries(series)
        self.activeSeries = series
        self._persistActiveProfile()
        print(f"Створено Series: {name}")

    def selectSeries(self) -> None:
        profile = self._requireProfile()
        if not profile.series:
            print("У поточному Profile немає серій.")
            return
        self._printSeries(profile)
        number = self._readInteger("Номер Series: ", minimum=1)
        if number > len(profile.series):
            raise ValueError("Номер Series поза межами списку.")
        self.activeSeries = profile.series[number - 1]
        print(f"Активна Series: {self.activeSeries.name}")

    def startMeasurement(self) -> None:
        self._requireSeries()
        self.recorder.startMeasurement()
        print("Вимірювання розпочато. Для завершення оберіть пункт 6.")

    def stopMeasurement(self) -> None:
        series = self._requireSeries()
        durationMs = self.recorder.stopMeasurement()
        print(f"Зафіксована тривалість: {durationMs} мс")

        existing_records = series.getRecords()
        default_index = max((record.index for record in existing_records), default=0) + 1

        while True:
            raw_index = input(f"Індекс Record [{default_index}]: ").strip()
            if not raw_index:
                index = default_index
                break

            try:
                index = int(raw_index)
            except ValueError:
                print("Введіть ціле число або залиште поле порожнім для автоіндексу.")
                continue

            if index < 1:
                print("Значення має бути не меншим за 1.")
                continue

            if any(record.index == index for record in existing_records):
                print("Такий індекс уже існує в цій Series. Введіть інший.")
                continue

            break

        label = input("Позначка (порожнє значення = GENERAL): ").strip() or "GENERAL"
        comment = input("Коментар (необов'язково): ").strip()
        record = self.recorder.createRecord(durationMs, index, label, comment)
        series.addRecord(record)
        self._persistActiveProfile()

        statistics = self.analyzer.calculateStatistics(series)
        print(f"Record додано. Середній час серії: {statistics['averageMs']:.2f} мс")

    def showStatistics(self) -> None:
        series = self._requireSeries()
        statistics = self.analyzer.calculateStatistics(series)
        print(f"\nСтатистика: {series.name}")
        self._printStatistics(statistics)
        print("Групування за label:")
        for label, records in self.analyzer.groupByLabel(series).items():
            print(f"  {label}: {len(records)} запис(ів)")

    def compareSeries(self) -> None:
        profile = self._requireProfile()
        if len(profile.series) < 2:
            print("Для порівняння потрібні щонайменше дві Series.")
            return
        self._printSeries(profile)
        first = self._readInteger("Номер першої Series: ", minimum=1)
        second = self._readInteger("Номер другої Series: ", minimum=1)
        if first > len(profile.series) or second > len(profile.series):
            raise ValueError("Номер Series поза межами списку.")
        if first == second:
            raise ValueError("Для порівняння виберіть дві різні Series.")

        result = self.analyzer.compare(profile.series[first - 1], profile.series[second - 1])
        print(f"\n{result['seriesA']['name']}:")
        self._printStatistics(result["seriesA"]["statistics"])
        print(f"\n{result['seriesB']['name']}:")
        self._printStatistics(result["seriesB"]["statistics"])
        difference = result["averageDifferenceMs"]
        if difference is None:
            print("Різницю середніх значень визначити неможливо: одна із серій порожня.")
        else:
            print(f"Різниця середніх (Series B - Series A): {difference:.2f} мс")

    def saveData(self) -> None:
        self._requireProfile()
        self._persistActiveProfile()
        print(f"Дані збережено: {self.activeProfilePath}")

    def exportCSV(self) -> None:
        series = self._requireSeries()
        default_name = self._safe_filename(series.name) + ".csv"
        raw_path = input(f"Шлях CSV [exports/{default_name}]: ").strip()
        path = Path(raw_path) if raw_path else Path("exports") / default_name
        self.storage.exportCSV(series, path)
        print(f"Series експортовано: {path}")

    def _persistActiveProfile(self) -> None:
        profile = self._requireProfile()
        if self.activeProfilePath is None:
            self.activeProfilePath = Path("data") / f"profile_{profile.id}.json"
        self.storage.saveJSON(profile, self.activeProfilePath)

    def _requireProfile(self) -> Profile:
        if self.activeProfile is None:
            raise RuntimeError("Спочатку створіть або завантажте Profile.")
        return self.activeProfile

    def _requireSeries(self) -> Series:
        if self.activeSeries is None:
            raise RuntimeError("Спочатку створіть або виберіть Series.")
        return self.activeSeries

    @staticmethod
    def _readRequired(prompt: str) -> str:
        value = input(prompt).strip()
        if not value:
            raise ValueError("Поле не може бути порожнім.")
        return value

    @staticmethod
    def _readInteger(prompt: str, minimum: int = 0) -> int:
        while True:
            value = input(prompt).strip()
            try:
                number = int(value)
            except ValueError:
                print("Введіть ціле число.")
                continue
            if number < minimum:
                print(f"Значення має бути не меншим за {minimum}.")
                continue
            return number

    @staticmethod
    def _printStatistics(statistics: dict) -> None:
        print(f"  Кількість: {statistics['count']}")
        #if statistics["count"] == 0:
        #    print("  Дані відсутні.")
        #    return
        print(f"  Середнє: {statistics['averageMs']:.2f} мс")
        print(f"  Мінімум: {statistics['minMs']} мс")
        print(f"  Максимум: {statistics['maxMs']} мс")

    @staticmethod
    def _printSeries(profile: Profile) -> None:
        print(f"\nSeries у Profile '{profile.name}':")
        for number, series in enumerate(profile.series, start=1):
            print(f"  {number}. {series.name} ({len(series.records)} записів)")

    @staticmethod
    def _safe_filename(value: str) -> str:
        cleaned = re.sub(r"[^\w.-]+", "_", value, flags=re.UNICODE).strip("_.")
        return cleaned or "series"
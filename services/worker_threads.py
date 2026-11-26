"""
services/worker_threads.py
============================
QThread wrappers around services.scanner / services.cleaner so the
scan/clean flow never blocks the UI thread. Progress is reported back to
the UI via Qt signals, which is what lets Quick Clean / Advanced Clean /
Privacy / Browsers tables populate live counts and the bottom status bar
show live Progress % and Space Recovered while a scan or clean runs.
"""

from __future__ import annotations
from PySide6.QtCore import QThread, Signal

from services import scanner, cleaner


class ScanWorker(QThread):
    progress = Signal(int, int, str)          # done, total, current_key
    category_done = Signal(str, int, int)      # key, file_count, size_bytes
    finished_scan = Signal(dict)                # key -> ScanResult

    def __init__(self, keys: list[str], parent=None):
        super().__init__(parent)
        self.keys = keys
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        results = {}
        total = len(self.keys)
        for i, key in enumerate(self.keys, start=1):
            if self._stop:
                break
            result = scanner.scan_category(key)
            results[key] = result
            self.category_done.emit(key, result.file_count, result.size_bytes)
            self.progress.emit(i, total, key)
        self.finished_scan.emit(results)


class CleanWorker(QThread):
    progress = Signal(int, int)                # percent, bytes_freed
    category_done = Signal(str, int, int)       # key, files_deleted, bytes_freed
    finished_clean = Signal(list)                 # list[CleanOutcome]

    def __init__(
        self,
        keys: list[str],
        dry_run: bool = True,
        skip_larger_than_gb: float | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.keys = keys
        self.dry_run = dry_run
        self.skip_larger_than_gb = skip_larger_than_gb
        self._stop = False
        self._bytes_so_far = 0

    def stop(self):
        self._stop = True

    def _should_stop(self):
        return self._stop

    def run(self):
        outcomes = []
        total = max(len(self.keys), 1)
        for i, key in enumerate(self.keys, start=1):
            if self._stop:
                break

            def _cb(files_deleted, bytes_freed, k=key):
                self._bytes_so_far += 0  # per-file granularity not tracked cumulatively here

            outcome = cleaner.clean_category(
                key,
                dry_run=self.dry_run,
                skip_larger_than_gb=self.skip_larger_than_gb,
                should_stop=self._should_stop,
            )
            outcomes.append(outcome)
            self._bytes_so_far += outcome.bytes_freed
            percent = int((i / total) * 100)
            self.category_done.emit(key, outcome.files_deleted, outcome.bytes_freed)
            self.progress.emit(percent, self._bytes_so_far)
        self.finished_clean.emit(outcomes)

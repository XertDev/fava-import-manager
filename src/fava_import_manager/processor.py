import logging
import shutil
from collections import defaultdict
from concurrent.futures.thread import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from typing import List, Dict, Optional

from beancount.core import data
from fava.core import FavaLedger
from fava.core.file import insert_entry

from . import ImporterConfig
from .importers_loader import ImportersRegistry
from .mapper import serialize_transaction
from .models import Operation, OpState, FileTask


class OperationProcessor:
    _executor: ThreadPoolExecutor
    _lock: Lock
    _ledger_lock: Lock

    _temp_directory: Optional[Path]
    _operation: Operation

    def __init__(self, registry: ImportersRegistry, ledger: FavaLedger) -> None:
        self._registry = registry
        self._ledger = ledger

        self._operation = Operation(OpState.UPLOADING)

        self._executor = ThreadPoolExecutor(max_workers=1)
        self._lock = Lock()
        self._ledger_lock = Lock()

    # --- Status --------------------------------------------------------------
    def is_done(self):
        with self._lock:
            return self._operation.state == OpState.DONE

    def status_data(self):
        with self._lock:
            return {
                "state": self._operation.state.name,
                "total_files": len(self._operation.files),
                "current_index": self._operation.current_index,
            }

    def review_data(self):
        with self._lock:
            if self._operation.state != OpState.AWAITING_REVIEW:
                return None

            file_task = self._operation.files[self._operation.current_index]

            response = {
                "state": self._operation.state.name,
                "file_index": self._operation.current_index,
                "file": {
                    "name": file_task.name,
                    "identified": file_task.identified,
                    "failed": file_task.failed,
                    "failure_reason": file_task.failure_reason,
                    "accepted": file_task.accepted,
                    "skipped": file_task.skipped,
                },
            }

            if file_task.identified:
                response["entries"] = list(
                    map(serialize_transaction, file_task.unreviewed_entries)
                )

            return response

    # --- Lifecycle ------------------------------------------------------------
    def start(self, files_dir: Path) -> None:
        files = []

        directory = Path(files_dir)
        for file in directory.glob("*"):
            if file.is_file():
                files.append(
                    FileTask(
                        path=file,
                        name=file.name,
                    )
                )

        with self._lock:
            self._operation.files = files
            self._operation.total = len(files)
            self._temp_directory = files_dir
            self._operation.current_index = 0

        self._executor.submit(self._process_file)

    def _check_current_awaiting_review(self, index: int):
        if self._operation.state != OpState.AWAITING_REVIEW:
            return False
        if self._operation.current_index != index:
            return False
        return True

    def _move_to_next_file(self):
        next_index = self._operation.current_index + 1
        if next_index >= len(self._operation.files):
            self._operation.state = OpState.SAVING
            self._executor.submit(self._save)
        else:
            self._operation.current_index = next_index
            self._operation.state = OpState.EXTRACTING

            self._executor.submit(self._process_file)

    def skip(self, index: int):
        with self._lock:
            if not self._check_current_awaiting_review(index):
                return False

            self._operation.files[self._operation.current_index].skipped = True
            self._move_to_next_file()

            return True

    def save_review(self, index: int, transactions: List[data.Transaction]):
        with self._lock:
            if not self._check_current_awaiting_review(index):
                return False

            file_task = self._operation.files[self._operation.current_index]
            file_task.reviewed_rows = transactions
            file_task.unreviewed_entries = []
            file_task.accepted = True

            self._move_to_next_file()

        return True

    def cleanup(self):
        with self._lock:
            self._executor.shutdown(wait=True)
            shutil.rmtree(self._temp_directory)

    # --- Helpers --------------------------------------------------------------
    def _get_existing_entries(self):
        with self._lock:
            accepted_entries = [
                entry.transaction
                for file_task in self._operation.files
                if file_task.processed and file_task.accepted
                for entry in file_task.reviewed_rows
            ]

        entries = list(self._ledger.all_entries)
        entries.extend(accepted_entries)

        return entries

    def _mark_file_as_processed(
        self, index: int, entries: data.Entries, importer_config: ImporterConfig
    ):
        file_task = self._operation.files[index]
        file_task.processed = True
        file_task.identified = True

        file_task.assigned_importer = importer_config
        file_task.unreviewed_entries = entries

    def _mark_file_as_not_identified(self, index: int):
        file_task = self._operation.files[index]
        file_task.processed = True
        file_task.identified = False

    def _mark_file_as_failed(self, index: int, reason: str):
        file_task = self._operation.files[index]
        file_task.processed = True
        file_task.identified = False

        file_task.failed = True
        file_task.failure_reason = reason

    def _process_file(self):
        with self._lock:
            if self._operation.files[self._operation.current_index].processed:
                return
            else:
                file_task_path = self._operation.files[
                    self._operation.current_index
                ].path

        importer_config = self._registry.identify(str(file_task_path))
        if not importer_config:
            logging.warning("[FIM] No importer found for %s", file_task_path)
            with self._lock:
                self._mark_file_as_not_identified(self._operation.current_index)
                self._operation.state = OpState.AWAITING_REVIEW

            return

        importer = importer_config.importer

        existing_entries = self._get_existing_entries()
        try:
            entries = importer.extract(str(file_task_path), existing_entries)
            importer.sort(entries)
            importer.deduplicate(entries, existing_entries)
        except Exception as e:
            with self._lock:
                self._mark_file_as_failed(self._operation.current_index, str(e))
                self._operation.state = OpState.AWAITING_REVIEW

            return

        with self._lock:
            self._mark_file_as_processed(
                self._operation.current_index, entries, importer_config
            )
            self._operation.state = OpState.AWAITING_REVIEW

    def _calculate_target_file(
        self, transaction: data.Transaction, file_task: FileTask
    ):
        ledger_target_template = file_task.assigned_importer.entry_file_template
        date = transaction.date

        return Path(
            ledger_target_template.format(
                year=date.year,
                month=date.month,
                day=date.day,
            )
        )

    def _save(self):
        with self._ledger_lock:
            all_transactions = []

            with self._lock:
                for file_task in self._operation.files:
                    if not file_task.accepted:
                        continue

                    all_transactions.extend(file_task.reviewed_rows)

            transactions_by_file: Dict[Path, List[data.Transaction]] = defaultdict(list)
            for transaction in all_transactions:
                target_file = self._calculate_target_file(transaction, file_task)
                transactions_by_file[target_file].append(transaction)

            file_module: Path = self._ledger.file
            with file_module._lock:
                self._ledger.changed()
                for file in transactions_by_file.keys():
                    file.parent.mkdir(parents=True, exist_ok=True)
                    if not file.exists():
                        file.touch()

                    for entry in transactions_by_file[file]:
                        try:
                            insert_entry(
                                entry,
                                file,
                                [],
                                self._ledger.fava_options.currency_column,
                                self._ledger.fava_options.indent,
                            )
                        except Exception as e:
                            logging.error(f"Failed to insert entry: {entry}")
                            logging.exception(e)
                            raise e

                        self._ledger.watcher.notify(file)
                        self._ledger.extensions.after_insert_entry(entry)

            with self._lock:
                self._operation.state = OpState.DONE

from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from beancount.core.data import Transaction

from src.fava_import_manager import ImporterConfig


class OpState(Enum):
    """
    - UPLOADING: saving files to temp dir
    - EXTRACTING: identify and extract
    - AWAITING_REVIEW: waiting for user to approve/skip/edit
    - SAVING: save all to ledger
    - ERROR
    """

    UPLOADING = auto()
    EXTRACTING = auto()
    AWAITING_REVIEW = auto()
    SAVING = auto()
    DONE = auto()
    ERROR = auto()


@dataclass
class ExtractSummary:
    period_from: Optional[str] = None  # (YYYY-MM-DD)
    period_to: Optional[str] = None  # (YYYY-MM-DD)


@dataclass
class LedgerTransaction:
    transaction: Transaction
    destination_path: Optional[Path]


@dataclass
class FileTask:
    path: Path
    name: str

    processed: bool = False
    identified: bool = False

    failed: bool = False
    failure_reason: Optional[str] = None

    skipped: bool = False
    accepted: bool = False

    assigned_importer: Optional[ImporterConfig] = None

    unreviewed_entries: List[Transaction] = field(default_factory=list)
    processed_rows: List[LedgerTransaction] = field(default_factory=list)


@dataclass
class Operation:
    state: OpState
    total: int = 0

    current_index: int = 0

    # Per-file tasks in upload order
    files: List[FileTask] = field(default_factory=list)

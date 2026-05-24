from __future__ import annotations

import logging
from pathlib import Path


def cleanup_op_dir(op_dir: Path) -> None:
    try:
        if not op_dir.exists():
            return

        for child in op_dir.iterdir():
            try:
                if child.is_file():
                    child.unlink()
            except Exception:
                logging.exception("[FIM] Failed deleting file: %s", child)

        op_dir.rmdir()

    except Exception:
        logging.exception("[FIM] Failed cleanup for dir: %s", op_dir)

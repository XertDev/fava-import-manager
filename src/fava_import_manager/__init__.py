import logging
import threading
import time
from pathlib import Path
from typing import Optional

from flask import request, jsonify
from fava.ext import FavaExtensionBase, extension_endpoint


class FavaImportManager(FavaExtensionBase):
    report_title = "Import Manager"
    has_js_module = True

    _op_lock: threading.Lock
    _current_op: Optional[dict] = None

    def __init__(self, ledger, config=None):
        logging.info("Import Manager init")
        super().__init__(ledger, config)

        self._op_lock = threading.Lock()
        self._current_op: Optional[dict] = None

        ledger_file = Path(self.ledger.beancount_file_path)

        self._tmp_root = ledger_file.parent / ".fim-tmp"
        self._tmp_root.mkdir(parents=True, exist_ok=True)

    def after_load_file(self) -> None:
        pass

    # ------------------------------
    # Helpers
    # ------------------------------

    def _set_current_op(self, op: dict) -> None:
        with self._op_lock:
            self._current_op = op

    def _get_current_op(self) -> Optional[dict]:
        with self._op_lock:
            return self._current_op

    def _clear_current_op(self) -> None:
        with self._op_lock:
            self._current_op = None

    def _cleanup_op_dir(
        self,
        op_dir: Path,
    ) -> None:
        try:
            if not op_dir.exists():
                return

            for child in op_dir.iterdir():
                try:
                    child.unlink()
                except Exception:
                    logging.exception(
                        "[FIM] Failed deleting file: %s",
                        child,
                    )

            op_dir.rmdir()

        except Exception:
            logging.exception(
                "[FIM] Failed cleanup for dir: %s",
                op_dir,
            )

    # =========================================================
    # Processing
    # =========================================================

    def _start_processing(self):
        def worker():
            logging.info("[FIM] Processing started")

            try:
                while True:
                    with self._op_lock:
                        op = self._current_op

                        if not op:
                            logging.warning("[FIM] Missing operation during processing")
                            return

                        if op["processed"] >= op["total"]:
                            op["processed"] = op["total"]
                            op["state"] = "done"

                            logging.info("[FIM] Processing completed")

                            return

                        op["processed"] += 1

                    time.sleep(1.0)

            except Exception:
                logging.exception("[FIM] Processing thread crashed")

                with self._op_lock:
                    if self._current_op:
                        self._current_op["state"] = "error"

        thread = threading.Thread(
            target=worker,
            name="fim-processing",
            daemon=True,
        )

        thread.start()

    # ------------------------------
    # Endpoints
    # ------------------------------
    @extension_endpoint(
        "upload", methods=["POST"]
    )  # POST /extension/fava-import-manager/upload
    def upload_endpoint(self):
        """Accept files, initialize an operation, and return its id + totals.

        Response JSON:
          { "op_id": str }
        """
        files = request.files.getlist("file")
        if not files:
            return jsonify({"error": "No files provided"}), 400

        with self._op_lock:
            existing = self._current_op
            if existing and existing["state"] == "pending":
                return jsonify({"error": "An operation is already in progress"}), 400

        op_id = str(time.time())
        op_dir = self._tmp_root / op_id
        op_dir.mkdir(parents=True, exist_ok=True)

        saved = 0
        try:
            for file in files:
                file.seek(0, 2)  # seek to end
                size = file.tell()
                file.seek(0)
                if size > 25 * 1024 * 1024:
                    logging.warning(
                        "[FIM] Skipping oversize file: %s (%.2f MiB)",
                        file.filename,
                        size / (1024 * 1024),
                    )
                    continue
                target_path = op_dir / Path(file.filename).name
                file.save(str(target_path))
                saved += 1
        except Exception:
            logging.exception("[FIM] Failed saving file")
            self._cleanup_op_dir(op_dir)
            return jsonify({"error": "Failed saving file"}), 500

        if saved == 0:
            self._cleanup_op_dir(op_dir)
            return jsonify({"error": "No valid files uploaded"}), 400

        operation = {
            "id": op_id,
            "state": "pending",
            "total": saved,
            "processed": 0,
            "dir": str(op_dir),
        }

        self._set_current_op(operation)
        self._start_processing()

        return jsonify({"op_id": op_id}), 200

    @extension_endpoint(
        "status", methods=["GET"]
    )  # GET /extension/fava-import-manager/status/
    def status_endpoint(self):
        op = self._get_current_op()
        if not op:
            return jsonify({"state": "idle"}), 200

        response = {
            "op_id": op["id"],
            "processed_files": int(op["processed"]),
            "total_files": int(op["total"]),
            "state": op["state"],
        }

        return jsonify(response), 200

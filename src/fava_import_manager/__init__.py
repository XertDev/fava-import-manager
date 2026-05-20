import logging
import threading
import time
from pathlib import Path
from typing import Optional

from flask import request, jsonify
from fava.ext import FavaExtensionBase, extension_endpoint
from .config import ImporterConfig, load_config, Config


class FavaImportManager(FavaExtensionBase):
    report_title = "Import Manager"
    has_js_module = True

    _op_lock: threading.Lock
    _current_op: Optional[dict] = None

    _root: Path
    _config_path: Optional[Path] = None

    _config: Optional[Config]

    def __init__(self, ledger, config=None):
        logging.info("Import Manager init")
        super().__init__(ledger, config)

        self._op_lock = threading.Lock()
        self._current_op: Optional[dict] = None

        ledger_file = Path(self.ledger.beancount_file_path)

        self._root = ledger_file.parent
        self._tmp_root = self._root / ".fim-tmp"
        self._tmp_root.mkdir(parents=True, exist_ok=True)

        self._config_path = Path(self.config["config"])

    def after_load_file(self) -> None:
        # Reload config/importers on ledger reload
        self._load_config()

    # ------------------------------
    # Config & Importers
    # ------------------------------
    def _load_config(self) -> None:
        if not self._config_path:
            logging.warning("[FIM] No config path configured")
            self._config = Config(importers=[])
            return

        cfg = None

        try:
            cfg = load_config(self._root / self._config_path)
        except Exception:
            logging.exception("[FIM] Failed to load configuration")
        finally:
            if not cfg:
                logging.warning("[FIM] No configuration loaded")
                self._config = Config(importers=[])
                return

        self._config = cfg

        logging.info("[FIM] Importers ready: %d", len(self._config.importers))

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
        with self._op_lock:
            self._current_op["state"] = "pending"

        def worker():
            logging.info("[FIM] Processing started")

            directory = Path(self._current_op["dir"])

            for file in directory.rglob("*"):
                if not file.is_file():
                    continue

                logging.info("[FIM] Processing file: %s", file)

                try:
                    self._process_single_file(file)
                    self._current_op["processed"] += 1
                except Exception:
                    logging.exception("[FIM] File processing crashed: %s", file)
                    self._current_op["processed"] += 1
                    continue
                    # todo: mark error per file
            with self._op_lock:
                self._current_op["state"] = "review"

        thread = threading.Thread(
            target=worker,
            name="fim-processing",
            daemon=True,
        )

        thread.start()

    def _process_single_file(self, file_path: Path) -> None:
        # Ensure importers loaded
        if not self._config.importers or len(self._config.importers) == 0:
            logging.warning(
                "[FIM] No importers configured; skipping identification for %s",
                file_path.name,
            )
            return

        importers = self._config.importers
        for importer_entry in importers:
            importer = importer_entry.importer
            logging.debug("[FIM] Trying %s with %s", file_path.name, importer.name)

            path = str(file_path)
            if importer.identify(path):
                logging.info(
                    "[FIM] Identified %s as supported by %s",
                    file_path.name,
                    importer.name,
                )
                print(importer.extract(path, list(self.ledger.all_entries)))
                return
        logging.info("[FIM] No importer found for %s", file_path.name)

    # ------------------------------
    # Endpoints
    # ------------------------------
    @extension_endpoint(
        "upload", methods=["POST"]
    )  # POST /extension/fava-import-manager/upload
    def upload_endpoint(self):
        """Accept files, initialize an operation, run identification+extract, and return its id.

        Response JSON:
          { "op_id": str }
        """
        files = request.files.getlist("file")
        if not files:
            return jsonify({"error": "No files provided"}), 400

        # Require at least one importer configured
        if not self._config.importers or len(self._config.importers) == 0:
            return (
                jsonify(
                    {
                        "error": "No importers configured. Provide fava_import_manager.toml with [[importers]]."
                    }
                ),
                400,
            )

        with self._op_lock:
            existing = self._current_op
            if existing:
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

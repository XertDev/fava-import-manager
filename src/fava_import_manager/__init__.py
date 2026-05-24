import logging
import shutil
import threading
import time
from pathlib import Path
from typing import Optional

from flask import request, jsonify
from fava.ext import FavaExtensionBase, extension_endpoint
from .config import ImporterConfig, load_config, Config
from .mapper import deserialize_transaction
from .importers_loader import ImportersRegistry
from .models import FileTask, Operation, OpState
from .processor import OperationProcessor


class FavaImportManager(FavaExtensionBase):
    report_title = "Import Manager"
    has_js_module = False

    _lock: threading.Lock
    _processor: Optional[OperationProcessor] = None

    _root: Path
    _config_path: Optional[Path] = None

    _config: Optional[Config]

    def __init__(self, ledger, config=None):
        logging.info("Import Manager init")
        super().__init__(ledger, config)

        self._lock = threading.Lock()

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
            self._registry = ImportersRegistry(self._config)
            return

        cfg = None

        try:
            cfg = load_config(self._root, self._root / self._config_path)
        except Exception:
            logging.exception("[FIM] Failed to load configuration")
        finally:
            if not cfg:
                logging.warning("[FIM] No configuration loaded")
                self._config = Config(
                    aggregate_bean_path=self._root / "import-manager.bean", importers=[]
                )
                self._registry = ImportersRegistry(self._config)
                return

        with self._lock:
            self._config = cfg
            self._registry = ImportersRegistry(self._config)

            if self._processor and not self._processor.is_done():
                self._processor.cleanup()
                self._processor = None

        logging.info("[FIM] Importers ready: %d", len(self._config.importers))

    # ------------------------------
    # Endpoints
    # ------------------------------
    @extension_endpoint("accounts", methods=["GET"])
    def accounts_endpoint(self):
        """
        List all available accounts.
        """
        accounts = self.ledger.accounts
        return jsonify(list(accounts.keys())), 200

    @extension_endpoint(
        "upload", methods=["POST"]
    )  # POST /extension/fava-import-manager/upload
    def upload_endpoint(self):
        """
        Accept files, initialize an operation, start an export process on the first file.
        Do nothing if an operation is already in progress.
        """
        files = request.files.getlist("file")
        if not files:
            return jsonify({"error": "No files provided"}), 400

        # Require at least one importer configured
        if not self._config.importers or len(self._config.importers) == 0:
            return (
                jsonify({"error": "No importers configured"}),
                400,
            )

        with self._lock:
            if self._processor is not None:
                return jsonify({"error": "An operation is already in progress"}), 400
            processor = OperationProcessor(
                self._config.aggregate_bean_path, self._registry, self.ledger
            )
            self._processor = processor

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

            with self._lock:
                self._processor = None

            shutil.rmtree(op_dir, ignore_errors=True)
            return jsonify({"error": "Failed saving file"}), 500

        if saved == 0:
            with self._lock:
                self._processor = None
            shutil.rmtree(op_dir, ignore_errors=True)
            return jsonify({"error": "No valid files uploaded"}), 400

        processor.start(op_dir)

        return "", 204

    @extension_endpoint(
        "status", methods=["GET"]
    )  # GET /extension/fava-import-manager/status/
    def status_endpoint(self):
        with self._lock:
            processor = self._processor

        if processor is None:
            return jsonify({"state": "idle"}), 200

        return jsonify(processor.status_data()), 200

    @extension_endpoint(
        "review", methods=["GET"]
    )  # GET /extension/fava-import-manager/review/
    def review_endpoint(self):
        with self._lock:
            processor = self._processor

        if processor is None:
            return jsonify({"error": "No operation in progress"}), 400

        return jsonify(processor.review_data()), 200

    @extension_endpoint(
        "review-skip", methods=["POST"]
    )  # POST /extension/fava-import-manager/review-skip
    def skip_review_endpoint(self):
        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({"error": "Missing payload"}), 400

        if "file_index" not in payload:
            return jsonify({"error": "Missing file_index"}), 400
        file_index = payload["file_index"]
        with self._lock:
            processor = self._processor

            if processor is None:
                return jsonify({"error": "No operation in progress"}), 400

            if processor.skip(file_index):
                return "", 204
            else:
                return jsonify({"error": "Invalid file_index"}), 400

    @extension_endpoint(
        "review-save", methods=["POST"]
    )  # POST /extension/fava-import-manager/review-save
    def save_review_endpoint(self):
        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({"error": "Missing payload"}), 400

        if "file_index" not in payload:
            return jsonify({"error": "Missing file_index"}), 400
        if "entries" not in payload:
            return jsonify({"error": "Missing entries"}), 400

        file_index = payload["file_index"]
        entries = payload["entries"]

        if not isinstance(entries, list):
            return (
                jsonify(
                    {
                        "error": "Invalid entries",
                        "reason": "Transaction list not provided",
                    }
                ),
                400,
            )

        try:
            transactions = [deserialize_transaction(entry) for entry in entries]
        except Exception as e:
            logging.exception("[FIM] Failed deserializing transaction")
            return jsonify({"error": "Invalid entries", "reason": str(e)}), 400

        with self._lock:
            processor = self._processor

            if processor is None:
                return jsonify({"error": "No operation in progress"}), 400

            if processor.save_review(file_index, transactions):
                return "", 204
            else:
                return jsonify({"error": "Failed to save review"}), 400

    @extension_endpoint("finish", methods=["POST"])
    def finish_endpoint(self):
        with self._lock:
            processor = self._processor
            if processor is None:
                return jsonify({"error": "No operation in progress"}), 400
            if not processor.is_done():
                return jsonify({"error": "Operation not finished"}), 400

            processor.cleanup()

            self._processor = None

            return "", 204

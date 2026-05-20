from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional
import runpy
import logging

from beangulp import Importer


@dataclass
class ImporterConfig:
    importer: Importer
    entry_file_template: str


@dataclass
class Config:
    importers: List[ImporterConfig] = field(default_factory=list)


def load_config(config_path: Path) -> Optional[Config]:
    if not config_path.exists():
        return None

    try:
        config_global = runpy.run_path(str(config_path))
    except Exception:
        logging.exception("[FIM] Failed to execute Python config: %s", config_path)
        return None

    # Prefer explicit CONFIG variable
    cfg = config_global.get("CONFIG")
    if isinstance(cfg, Config):
        return cfg

    logging.error("[FIM] No CONFIG found in %s", config_path)
    return None

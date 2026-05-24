import logging
from typing import Optional

from .config import Config, ImporterConfig


class ImportersRegistry:
    def __init__(self, cfg: Config) -> None:
        self._cfg = cfg

    def identify(self, path: str) -> Optional[ImporterConfig]:
        for conf in self._cfg.importers:
            try:
                if conf.importer.identify(path):
                    return conf
            except Exception:
                logging.exception(
                    "[FIM] identify() crashed for %s on %s", conf.importer, path
                )
        return None

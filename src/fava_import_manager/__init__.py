import logging

from fava.ext import FavaExtensionBase


class FavaImportManager(FavaExtensionBase):
    report_title = "Import Manager"
    has_js_module = True

    def __init__(self, ledger, config=None):
        logging.info("Import Manager")
        super().__init__(ledger, config)

    def after_load_file(self) -> None:
        pass

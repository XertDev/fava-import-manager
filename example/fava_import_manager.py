import csv
from datetime import datetime
from pathlib import Path

from beancount import D
from beancount.core import data, flags
from beangulp import Importer

from fava_import_manager import Config, ImporterConfig

EXPECTED_HEADERS = [
    "date",
    "payee",
    "narration",
    "amount",
    "currency",
    "from",
    "to",
]


class SimpleCSVImporter(Importer):
    filename_hint: str = "simple"  # substring to help identify by name
    default_inflow_account: str = "Assets:Savings"
    default_outflow_account: str = "Expenses:Misc"

    def account(self, filepath: str) -> data.Account:
        return self.default_inflow_account

    def identify(self, filepath: str) -> bool:
        p = Path(filepath)
        name = p.name.lower()

        if not name.endswith(".csv") and self.filename_hint not in name:
            return False

        return True

    def cmp(self, lhs: data.Transaction, rhs: data.Transaction) -> bool:
        return lhs.date == rhs.date and lhs.payee == rhs.payee

    def extract(self, filepath: str, existing: data.Entries) -> data.Entries:
        entries: data.Entries = []

        with open(filepath, "r", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)

            for idx, row in enumerate(reader):
                date_s = row.get("date").strip()
                payee = row.get("payee").strip()
                narration = row.get("narration").strip()
                amount_s = row.get("amount").strip()
                currency = row.get("currency").strip().upper()
                acc_from = row.get("from").strip()
                acc_to = row.get("to").strip()

                transaction_date = datetime.strptime(date_s, "%Y-%m-%d").date()

                amount = float(amount_s)

                if amount >= 0:
                    acc_to = acc_to or self.cfg.default_inflow_account
                    acc_from = acc_from or "Equity:Savings"
                else:
                    acc_from = acc_from or self.cfg.default_outflow_account
                    acc_to = acc_to or "Equity:Savings"

                amount = D(str(amount))

                postings = [
                    data.Posting(
                        acc_from, data.Amount(amount, currency), None, None, None, None
                    ),
                    data.Posting(acc_to, None, None, None, None, None),
                ]

                meta = data.new_metadata(filepath, idx)

                transaction = data.Transaction(
                    meta,
                    transaction_date,
                    flags.FLAG_OKAY,
                    payee,
                    narration,
                    frozenset(set()),
                    frozenset(set()),
                    postings,
                )

                entries.append(transaction)

        return entries


CONFIG = Config(
    aggregate_bean_path=Path("example/simple/import-manager.bean"),
    importers=[
        ImporterConfig(
            importer=SimpleCSVImporter(),
            entry_file_template="example/simple/{year}/{month}/data.bean",
        )
    ],
)

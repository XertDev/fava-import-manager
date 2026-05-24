from typing import Any

from beancount.core import data
from beancount.core.position import to_string


def serialize_posting(posting: data.Posting):
    posting_amount = to_string(posting) if posting.units is not None else ""

    if posting.price is not None:
        posting_amount += f" @ {to_string(posting.price)}"

    return {
        "meta": posting.meta,
        "account": posting.account,
        "amount": posting_amount,
    }


def serialize_transaction(transaction: data.Transaction) -> dict[str, Any]:
    return {
        "meta": transaction.meta,
        "date": str(transaction.date),
        "flag": transaction.flag,
        "payee": transaction.payee,
        "narration": transaction.narration,
        "tags": transaction.tags,
        "links": transaction.links,
        "postings": list(map(serialize_posting, transaction.postings)),
    }

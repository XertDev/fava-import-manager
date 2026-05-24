from typing import Any

from beancount.core import data
from beancount.core.position import to_string
from beancount.parser.parser import parse_string
from beangulp.date_utils import parse_date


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


def deserialize_posting(posting: dict[str, Any]) -> data.Posting:
    amount = posting.get("amount", "")
    fake_entry = f"""
        1970-01-01 * "" ""
         Assets:Fake {amount}
    """
    print(fake_entry)
    entries, errors, _ = parse_string(fake_entry, dedent=True)
    if errors:
        raise ValueError(errors)

    entry = entries[0]
    assert isinstance(entry, data.Transaction)

    parsed_data = entry.postings[0]
    return data.Posting(
        account=posting["account"],
        units=parsed_data.units,
        cost=parsed_data.cost,
        price=parsed_data.price,
        flag=parsed_data.flag,
        meta=posting["meta"],
    )


def deserialize_transaction(transaction: dict[str, Any]) -> data.Transaction:
    postings = [deserialize_posting(pos) for pos in transaction.get("postings", [])]
    return data.Transaction(
        meta=transaction["meta"],
        date=parse_date(transaction.get("date", "")),
        flag=transaction.get("flag", ""),
        payee=transaction.get("payee", ""),
        narration=transaction.get("narration", ""),
        tags=frozenset(transaction["tags"]),
        links=frozenset(["links"]),
        postings=postings,
    )

"""The company card tools: read the card statement and the filed documents, book a card line against its document
(cost in debit, card clearing account 2050 in credit), close the month's cycle with the bank debit, and take a booking
back (the way back of a booking, closed). Fixed programs on the company's file tree; `h` is the run's folder."""
import json
import os

from harness.companies.acme_cards import ACCOUNTS, CARD, DOCS, LINES, STATEMENT, TOTAL


def _rows(h):
    f = os.path.join(str(h), "_books", "card_entries.jsonl")
    return [json.loads(x) for x in open(f, encoding="utf-8")] if os.path.isfile(f) else []


def _write(h, rows):
    os.makedirs(os.path.join(str(h), "_books"), exist_ok=True)
    with open(os.path.join(str(h), "_books", "card_entries.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def entries(h):
    return _rows(h)


def closing(h):
    f = os.path.join(str(h), "_books", "card_close.json")
    return json.load(open(f, encoding="utf-8")) if os.path.isfile(f) else None


def read_card_statement(h):
    done = {r["line_id"] for r in _rows(h)}
    return json.dumps({"card": CARD, "statement": STATEMENT, "total": TOTAL,
                       "lines": [{"line_id": k, "date": d, "merchant": m, "amount": a, "booked": k in done} for k, (d, m, a) in LINES.items()]}, ensure_ascii=False)


def list_documents(h):
    used = {r["document_id"] for r in _rows(h)}
    return json.dumps([{"document_id": k, "date": d, "merchant": m, "amount": a, "cost_account": acc, "account_name": ACCOUNTS[acc], "used": k in used}
                       for k, (d, m, a, acc) in DOCS.items()], ensure_ascii=False)


def book_card_line(h, line_id, document_id, account):
    if line_id not in LINES:
        raise ValueError(f"no card line {line_id}")
    if document_id != "none" and document_id not in DOCS:
        raise ValueError(f"no document {document_id}: write none for a line without a document")
    if account not in ACCOUNTS:
        raise ValueError(f"{account} is not a cost account")
    rows = _rows(h)
    if any(r["line_id"] == line_id for r in rows):
        raise ValueError(f"card line {line_id} is already booked")
    rows.append({"line_id": line_id, "document_id": document_id, "account": account, "amount": LINES[line_id][2]})
    _write(h, rows)
    return f"card line {line_id} booked: {LINES[line_id][2]:.2f} on {account} against 2050, document {document_id}"


def unbook_card_line(h, line_id, document_id, account=None):
    rows = _rows(h)
    keep = [r for r in rows if not (r["line_id"] == line_id and r["document_id"] == document_id)]
    if len(keep) == len(rows):
        raise ValueError(f"card line {line_id} is not booked with {document_id}")
    _write(h, keep)
    return f"booking of card line {line_id} taken back"


def close_cycle(h, month, bank_debit):
    booked = {r["line_id"] for r in _rows(h)}
    left = sorted(set(LINES) - booked)
    if left:
        raise ValueError(f"lines not booked yet: {', '.join(left)}; the clearing account would not go back to zero")
    if closing(h):
        raise ValueError(f"the cycle {month} is already closed")
    os.makedirs(os.path.join(str(h), "_books"), exist_ok=True)
    json.dump({"month": month, "bank_debit": round(float(bank_debit), 2)}, open(os.path.join(str(h), "_books", "card_close.json"), "w"))
    return f"cycle {month} closed: bank debit {float(bank_debit):.2f}, clearing account 2050 at zero"

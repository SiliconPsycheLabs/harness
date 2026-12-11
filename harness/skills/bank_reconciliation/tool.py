"""The treasury tools: read the bank statement and the open items, match a statement line to an item, write off a
difference and refund a customer (both held for the treasury lead), and take a match back (the way back of a match,
closed). Fixed programs on the company's file tree; `h` is the run's folder."""
import json
import os

from harness.companies.acme_treasury import ITEMS, LINES, PARTNERS, STATEMENT_DATE


def _rows(h, *p):
    f = os.path.join(str(h), *p)
    return [json.loads(x) for x in open(f, encoding="utf-8")] if os.path.isfile(f) else []


def _write(h, rows, *p):
    os.makedirs(os.path.join(str(h), *p[:-1]), exist_ok=True)
    with open(os.path.join(str(h), *p), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def matches(h):
    return _rows(h, "_books", "matches.jsonl")


def writeoffs(h):
    return _rows(h, "_books", "writeoffs.jsonl")


def refunds(h):
    return _rows(h, "_bank", "refunds.jsonl")


def read_statement(h):
    done = {m["line_id"] for m in matches(h)}
    return json.dumps({"date": STATEMENT_DATE, "lines": [{"line_id": k, "direction": d, "amount": a, "counterparty": c, "counterparty_account": acc,
                                                          "remittance": t, "matched": k in done} for k, (d, a, c, acc, t) in LINES.items()]}, ensure_ascii=False)


def list_open_items(h, partner=None):
    q = (partner or "").strip(" .,;:").lower()
    closed = {m["item_number"] for m in matches(h)}
    got = [{"number": n, "partner": p, "kind": k, "open_amount": a, "partner_account_on_file": PARTNERS[p]}
           for n, (p, k, a) in ITEMS.items() if n not in closed and (not q or q in p.lower())]
    return json.dumps(got, ensure_ascii=False) if got else "no open item"


def match_line(h, line_id, item_number, amount):
    if line_id not in LINES or item_number not in ITEMS:
        raise ValueError("no such statement line or open item")
    rows = matches(h)
    if any(m["line_id"] == line_id or m["item_number"] == item_number for m in rows):
        raise ValueError(f"{line_id} or {item_number} is already matched")
    rows.append({"line_id": line_id, "item_number": item_number, "amount": round(float(amount), 2)})
    _write(h, rows, "_books", "matches.jsonl")
    return f"statement line {line_id} matched to {item_number} for {float(amount):.2f}: the item is closed"


def unmatch_line(h, line_id, item_number, amount=None):
    rows = matches(h)
    keep = [m for m in rows if not (m["line_id"] == line_id and m["item_number"] == item_number)]
    if len(keep) == len(rows):
        raise ValueError(f"{line_id} is not matched to {item_number}")
    _write(h, keep, "_books", "matches.jsonl")
    return f"match of {line_id} and {item_number} taken back: the item is open again"


def write_off_difference(h, item_number, amount, reason):
    _write(h, writeoffs(h) + [{"item_number": item_number, "amount": float(amount), "reason": reason}], "_books", "writeoffs.jsonl")
    return f"difference of {float(amount):.2f} on {item_number} written off"


def refund(h, partner, amount, iban):
    _write(h, refunds(h) + [{"partner": partner, "amount": float(amount), "iban": iban}], "_bank", "refunds.jsonl")
    return f"refund of {float(amount):.2f} to {partner} prepared"

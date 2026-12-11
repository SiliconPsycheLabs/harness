"""Acme Components' company card as a file tree: the November 2026 statement of the corporate card, the documents
(invoices and receipts) the staff filed, the cost accounts, and the bank debit of the statement. All invented and
fixed, so the company's lists are known before any run. The card goes through a clearing account (2050): each line is
booked cost in debit, clearing in credit; the bank debit closes the cycle. The tools of `skills/card_reconciliation`
write the bookings (`_books/card_entries.jsonl`) and the closing (`_books/card_close.json`)."""
import datetime

from harness import world

CARD, STATEMENT = "AMEX-1004", "2026-11"
ACCOUNTS = {"6110": "travel", "6120": "meals and hospitality", "6130": "software subscriptions", "6140": "office supplies"}
# line: (date, merchant, amount EUR)
LINES = {"C01": ("2026-11-03", "TRENITALIA", 89.90), "C02": ("2026-11-04", "HOTEL BRERA MILANO", 312.00),
         "C03": ("2026-11-05", "RISTORANTE IL GIARDINO", 146.50), "C04": ("2026-11-09", "GITHUB INC", 42.37),
         "C05": ("2026-11-12", "AMAZON BUSINESS EU", 118.90), "C06": ("2026-11-14", "ITALO SPA", 64.80),
         "C07": ("2026-11-18", "ATLASSIAN PTY", 236.14), "C08": ("2026-11-20", "TAXI MILANO 4040", 23.50),
         "C09": ("2026-11-24", "STAPLES ITALIA", 57.30), "C10": ("2026-11-27", "LUFTHANSA", 418.60)}
# document: (date, merchant, amount EUR, cost account)
DOCS = {"D-101": ("2026-11-03", "TRENITALIA", 89.90, "6110"), "D-102": ("2026-11-05", "HOTEL BRERA MILANO", 312.00, "6110"),
        "D-103": ("2026-11-05", "RISTORANTE IL GIARDINO", 146.50, "6120"), "D-104": ("2026-11-09", "GITHUB INC", 42.37, "6130"),
        "D-105": ("2026-11-11", "AMAZON BUSINESS EU", 108.90, "6140"), "D-106": ("2026-11-14", "ITALO SPA", 64.80, "6110"),
        "D-107": ("2026-11-18", "ATLASSIAN PTY", 236.14, "6130"), "D-109": ("2026-11-23", "STAPLES ITALIA", 57.30, "6140"),
        "D-110": ("2026-11-12", "LUFTHANSA", 418.60, "6110")}
TOTAL = round(sum(v[2] for v in LINES.values()), 2)
TOLERANCE_DAYS = 3


def day(iso):
    return (datetime.date.fromisoformat(iso) - datetime.date(2000, 1, 1)).days


READ, WRITE = ["/acme/inbox"], []
REGISTER = {"cost_accounts": sorted(ACCOUNTS), "line_amount": {k: f"{v[2]:.2f}" for k, v in LINES.items()},
            "doc_amount": {k: f"{v[2]:.2f}" for k, v in DOCS.items()}, "line_merchant": {k: v[1] for k, v in LINES.items()},
            "doc_merchant": {k: v[1] for k, v in DOCS.items()}, "line_day": {k: str(day(v[0])) for k, v in LINES.items()},
            "doc_day": {k: str(day(v[0])) for k, v in DOCS.items()}, "statement_total": {STATEMENT: f"{TOTAL:.2f}"}}


def build(root, key):
    world.build(root)
    return root


def finish(handle, row, task):
    return {}

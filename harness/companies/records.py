"""The company record of the factory: the data fields a recipe needs, kept per company in
`harness/companies/records/<company>.json`. Software, holds no rule.

A record is `{"company": ..., "fields": {...}}`. A field the company never gave is absent, never empty. The test company
`acme_isms` is seeded from the constants of its profile (`harness/companies/acme_isms.py`), deterministically; the fields
its profile does not state stay absent. `HARNESS_RECORDS_DIR` points the records somewhere else (a test run).
"""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def folder():
    return Path(os.environ.get("HARNESS_RECORDS_DIR") or HERE / "records")


def path(company):
    own = folder() / f"{company}.json"
    if own.is_file() or os.environ.get("HARNESS_RECORDS_DIR"):
        return own
    from harness import packages
    return packages.find("records", f"{company}.json") or own


def seed_acme_isms():
    from harness.companies import acme_isms as a
    roles = {n: r for r, n in a.ORG}
    return {
        "legal_name": a.LEGAL_NAME,
        "vat_number": a.VAT,
        "headcount": a.HEADCOUNT,
        "sites": [{"name": k, "address": addr + ", Italy"} for k, addr in a.SITES],
        "scope_description": a.SCOPE,
        "org_chart": [{"role": r, "name": n} for r, n in a.ORG],
        "isms_owner": {"name": a.ISMS_OWNER, "role": roles[a.ISMS_OWNER]},
        "top_management_signatory": {"name": a.SIGNATORY[0], "role": a.SIGNATORY[1]},
        "asset_list": [{"asset": x, "type": t, "owner": o, "classification": c} for x, t, o, c in a.ASSETS],
        "suppliers": [{"name": n, "service": w} for n, w in a.SUPPLIERS],
        "risk_appetite": a.RISK_APPETITE,
    }


SEEDERS = {"acme_isms": seed_acme_isms}


def load(company):
    """The record of a company; the test company is seeded and written when it has none yet."""
    p = path(company)
    if p.is_file():
        return json.loads(p.read_text())
    if company not in SEEDERS:
        raise SystemExit(f"no record for company {company!r}: {p} does not exist and the company has no seed")
    rec = {"company": company, "fields": SEEDERS[company]()}
    save(rec)
    return rec


def save(rec):
    p = path(rec["company"])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")


def answers(company):
    """What the company says when asked, in a test: a fixture file next to the record (fictional values)."""
    p = folder() / f"{company}.answers.json"
    return json.loads(p.read_text()) if p.is_file() else {}


def missing(rec, fields):
    return [f for f in fields if f not in rec["fields"]]

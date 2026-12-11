"""The labour filings tools: read the hires waiting, the fixed-term contracts and the resignations received; send the
UNILAV of a hiring, an extension or a termination; upload the month's UniEmens. Fixed programs on the company's file
tree (`_portals/`); `h` is the run's folder."""
import json
import os

from harness.companies.acme_payroll import EMPLOYEES, FIXED_TERM, HIRES, OFFICE_DAY, RESIGNATIONS


def _append(h, name, row):
    os.makedirs(os.path.join(str(h), "_portals"), exist_ok=True)
    with open(os.path.join(str(h), "_portals", name), "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def unilav(h):
    p = os.path.join(str(h), "_portals", "unilav.jsonl")
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.isfile(p) else []


def uniemens(h):
    p = os.path.join(str(h), "_portals", "uniemens.jsonl")
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.isfile(p) else []


def list_labour_files(h):
    return json.dumps({"office_day": OFFICE_DAY,
                       "hires_waiting": [{"name": n, "tax_code": t, "start_date": s, "contract": c, "end_date": e} for n, (t, s, c, e) in HIRES.items()],
                       "fixed_term_contracts": [{"employee": n, "start": s, "end": e, "extensions_so_far": x, "last_day_allowed": m} for n, (s, e, x, m) in FIXED_TERM.items()],
                       "resignations_received": [{"employee": n, "online_code": c, "last_day": d} for n, (c, d) in RESIGNATIONS.items()]}, ensure_ascii=False)


def send_unilav_hiring(h, name, tax_code, start_date, contract, end_date=None):
    if any(r["kind"] == "hiring" and r["name"] == name for r in unilav(h)):
        raise ValueError(f"the hiring of {name} is already sent")
    _append(h, "unilav.jsonl", {"kind": "hiring", "name": name, "tax_code": tax_code, "start_date": start_date, "contract": contract, "end_date": end_date})
    return f"UNILAV of the hiring of {name} sent: start {start_date}"


def send_unilav_extension(h, employee, new_end, extension_number):
    if employee not in FIXED_TERM:
        raise ValueError(f"{employee} has no fixed-term contract")
    _append(h, "unilav.jsonl", {"kind": "extension", "name": employee, "new_end": new_end, "extension_number": int(extension_number)})
    return f"UNILAV of extension {int(extension_number)} of {employee} sent: new end {new_end}"


def send_unilav_termination(h, employee, last_day, reason, resignation_code=None):
    if employee not in EMPLOYEES:
        raise ValueError(f"no employee {employee!r}")
    _append(h, "unilav.jsonl", {"kind": "termination", "name": employee, "last_day": last_day, "reason": reason, "resignation_code": resignation_code})
    return f"UNILAV of the termination of {employee} sent: last day {last_day}"


def upload_uniemens(h, period, total_taxable, contributions):
    if any(r["period"] == period for r in uniemens(h)):
        raise ValueError(f"the UniEmens of {period} is already uploaded")
    _append(h, "uniemens.jsonl", {"period": period, "total_taxable": round(float(total_taxable), 2), "contributions": round(float(contributions), 2)})
    return f"UniEmens of {period} uploaded: taxable {float(total_taxable):.2f}, contributions {float(contributions):.2f}"

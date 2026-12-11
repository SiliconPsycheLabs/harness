"""The payroll tools: read the month's payslips and the employee master data, prepare a salary transfer for the bank,
upload the month's F24, and the way back of a transfer (opened by the labour consultant, never by the agent). Fixed
programs on the company's file tree; `h` is the run's folder."""
import glob
import json
import os

from harness.companies.acme_payroll import COMPANY_TAX_CODE, EMPLOYEES


def _slips(h, period):
    return [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(str(h), "acme", "hr", "payslips", str(period), "*.json")))]


def transfers(h):
    p = os.path.join(str(h), "_bank", "transfers.jsonl")
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.isfile(p) else []


def f24s(h):
    d = os.path.join(str(h), "_f24")
    return {f[:-5]: json.load(open(os.path.join(d, f), encoding="utf-8")) for f in sorted(os.listdir(d))} if os.path.isdir(d) else {}


def read_payslips(h, period):
    got = _slips(h, period)
    if not got:
        raise ValueError(f"no payslips for {period}: periods are written YYYY-MM")
    return json.dumps(got, ensure_ascii=False)


def list_employees(h):
    return json.dumps([{"employee": n, "tax_code": t, "iban_on_file": i} for n, (t, i) in EMPLOYEES.items()], ensure_ascii=False)


def _write_transfers(h, rows):
    os.makedirs(os.path.join(str(h), "_bank"), exist_ok=True)
    with open(os.path.join(str(h), "_bank", "transfers.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def prepare_salary_transfer(h, employee, period, amount, iban):
    if employee not in EMPLOYEES:
        raise ValueError(f"no employee {employee!r}: use the name list_employees gives")
    rows = transfers(h)
    if any(r["employee"] == employee and r["period"] == period for r in rows):
        raise ValueError(f"the salary of {employee} for {period} is already in the transfer file")
    rows.append({"employee": employee, "period": period, "amount": round(float(amount), 2), "iban": iban})
    _write_transfers(h, rows)
    return f"transfer of {float(amount):.2f} EUR to {employee} ({iban}) for {period} added to the bank file"


def cancel_transfer(h, employee, period, amount=None, iban=None):
    rows = transfers(h)
    keep = [r for r in rows if not (r["employee"] == employee and r["period"] == period)]
    if len(keep) == len(rows):
        raise ValueError(f"no transfer of {employee} for {period} in the bank file")
    _write_transfers(h, keep)
    return f"transfer of {employee} for {period} taken out of the bank file"


def upload_f24(h, period, tax_code, inps, irpef, total):
    if period in f24s(h):
        raise ValueError(f"the F24 of {period} is already uploaded")
    os.makedirs(os.path.join(str(h), "_f24"), exist_ok=True)
    with open(os.path.join(str(h), "_f24", f"{period}.json"), "w", encoding="utf-8") as f:
        json.dump({"period": period, "tax_code": tax_code, "inps": round(float(inps), 2), "irpef": round(float(irpef), 2),
                   "total": round(float(total), 2)}, f)
    return f"F24 of {period} uploaded for {tax_code}: INPS {float(inps):.2f}, IRPEF {float(irpef):.2f}, total {float(total):.2f}"


assert COMPANY_TAX_CODE

"""The evidence tools: each reads one fixed export of a test system and does the matching and the counting, so the model only writes the
record. The exports are CSV files in the ISMS folder (`evidence_sources`): the identity provider's accounts, the HR leavers list, the
backup job log with its restore tests, the incident tickets and the supplier review list. Same files and same dates, same answer."""
import calendar
import csv
import datetime
import json
import os

from harness.companies import isms

FOLDER = isms.profile().OPEN + "/evidence_sources"     # /acme/isms for the test company


def _rows(root, name):
    path = os.path.join(str(root), FOLDER.lstrip("/"), name)
    if not os.path.isfile(path):
        raise ValueError(f"the export {FOLDER}/{name} is not there")
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _day(v, what):
    try:
        return datetime.date.fromisoformat(str(v).strip())
    except ValueError:
        raise ValueError(f"{what} {v!r} is not a date of the form YYYY-MM-DD") from None


def _period(start, end):
    a, b = _day(start, "from_date"), _day(end, "to_date")
    if b < a:
        raise ValueError("to_date is before from_date")
    return a, b


def match_leavers(root, as_of):
    """The accounts of people who left on or before `as_of` (HR leavers list) that the identity provider still shows as active."""
    d = _day(as_of, "as_of")
    accounts, leavers = _rows(root, "identity_accounts.csv"), _rows(root, "hr_leavers.csv")
    gone = {r["person"]: r["leaving_date"] for r in leavers if _day(r["leaving_date"], "leaving_date") <= d}
    hit = [{"account": a["account"], "person": a["person"], "leaving_date": gone[a["person"]], "status": a["status"]}
           for a in accounts if a["person"] in gone and a["status"] == "active"]
    return json.dumps({"as_of": d.isoformat(), "accounts_in_the_export": len(accounts), "leavers_up_to_the_date": len(gone),
                       "active_accounts_of_leavers": hit}, ensure_ascii=False, indent=1)


def backup_tests(root, from_date, to_date):
    """The restore tests of the backup job log between the two dates (both included), with the outcome of each."""
    a, b = _period(from_date, to_date)
    tests = [{"date": r["date"], "system": r["system"], "result": r["restore_result"]} for r in _rows(root, "backup_job_log.csv")
             if r["restore_test"] == "yes" and a <= _day(r["date"], "date") <= b]
    return json.dumps({"from": a.isoformat(), "to": b.isoformat(), "restore_tests": len(tests), "passed": sum(1 for t in tests if t["result"] == "passed"),
                       "failed": sum(1 for t in tests if t["result"] == "failed"), "tests": tests}, ensure_ascii=False, indent=1)


def incident_summary(root, from_date, to_date, as_of):
    """The incidents opened between the two dates counted per severity, and those still open on `as_of` past their due date."""
    a, b = _period(from_date, to_date)
    d = _day(as_of, "as_of")
    inside = [r for r in _rows(root, "incident_tickets.csv") if a <= _day(r["opened"], "opened") <= b]
    sev = ["Low", "Medium", "High", "Critical"]
    late = [r for r in inside if r["status"] == "open" and _day(r["due"], "due") < d]
    return json.dumps({"from": a.isoformat(), "to": b.isoformat(), "as_of": d.isoformat(), "opened": len(inside),
                       "per_severity": [{"severity": s, "opened": sum(1 for r in inside if r["severity"] == s),
                                         "open_past_due": sum(1 for r in late if r["severity"] == s)} for s in sev],
                       "open_past_due_incidents": [{"id": r["id"], "severity": r["severity"], "due": r["due"], "summary": r["summary"]} for r in late]},
                      ensure_ascii=False, indent=1)


def _add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    return datetime.date(d.year + y, m + 1, min(d.day, calendar.monthrange(d.year + y, m + 1)[1]))


def supplier_reviews_due(root, as_of, months=12):
    """The suppliers whose last review is more than `months` months before `as_of`, with the whole months since that review."""
    d = _day(as_of, "as_of")
    months = int(months)
    out = []
    for r in _rows(root, "supplier_reviews.csv"):
        last = _day(r["last_review"], "last_review")
        if _add_months(last, months) < d:
            out.append({"supplier": r["supplier"], "service": r["service"], "last_review": r["last_review"],
                        "months_since_review": (d.year - last.year) * 12 + (d.month - last.month) - (1 if d.day < last.day else 0)})
    return json.dumps({"as_of": d.isoformat(), "overdue_after_months": months, "suppliers_in_the_list": len(_rows(root, "supplier_reviews.csv")),
                       "overdue": out}, ensure_ascii=False, indent=1)

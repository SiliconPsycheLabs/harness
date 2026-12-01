"""The fixed exports of Acme's test systems that the evidence skill reads: the identity provider's accounts, the HR leavers list, the
backup job log with its restore tests, the incident tickets and the supplier review list. Everything is built from one seed, so the
same call gives the same files; the expected figures are computed here from the Python lists, apart from the tools that read the CSV
files (`iso27001_evidence/tool.py`), so a check compares two independent readings of the same data."""
import csv
import datetime
import io
import os
import random

from harness.companies import acme_isms as P

OPEN = P.OPEN
FOLDER = OPEN + "/evidence_sources"
EVIDENCE = OPEN + "/evidence"
FILES = {"accounts": "identity_accounts.csv", "leavers": "hr_leavers.csv", "backup": "backup_job_log.csv", "incidents": "incident_tickets.csv",
         "suppliers": "supplier_reviews.csv"}
D = datetime.date

_R = random.Random(27001)
_FIRST = ["Marco", "Sara", "Davide", "Elena", "Giorgio", "Chiara", "Matteo", "Irene", "Luca", "Silvia", "Andrea", "Marta", "Fabio", "Giulia", "Stefano",
          "Laura", "Nicola", "Paola", "Simone", "Valeria", "Enrico", "Monica"]
_LAST = ["Bellini", "Ortolani", "Conti", "Rinaldi", "Valli", "Fontana", "Serra", "Basile", "Pagano", "Monti", "Gallo", "Riva", "Costa", "Longo", "Parisi",
         "Moretti", "Ferrante", "Leone", "Bruno", "Marchi", "Greco", "Villa"]
DEPARTMENTS = [a for a, _ in P.AUDIT_AREAS]


def _account(person):
    return ".".join(person.lower().split())


EXTRA = [f"{f} {l}" for f, l in zip(_FIRST, _LAST)]
STAFF_PEOPLE = P.PEOPLE + EXTRA                                   # 8 from the organisation chart, 22 more
LEAVERS = [  # (person, leaving date, account still active?)
    (EXTRA[1], D(2027, 1, 15), True), (EXTRA[4], D(2027, 2, 26), False), (EXTRA[7], D(2027, 3, 31), True), (EXTRA[10], D(2027, 4, 22), True),
    (EXTRA[13], D(2027, 5, 14), False), (EXTRA[16], D(2027, 6, 11), True), (EXTRA[19], D(2027, 7, 16), True)]   # the last leaves after the review date


def accounts():
    rows = []
    leaving = {p: (d, active) for p, d, active in LEAVERS}
    for i, p in enumerate(STAFF_PEOPLE):
        dep = DEPARTMENTS[i % len(DEPARTMENTS)]
        active = leaving[p][1] if p in leaving else True
        last = (leaving[p][0] + datetime.timedelta(days=_R.randint(0, 3))) if p in leaving else D(2027, 6, 20) + datetime.timedelta(days=_R.randint(0, 9))
        rows.append({"account": _account(p), "person": p, "department": dep, "status": "active" if active else "disabled", "last_login": last.isoformat()})
    rows += [{"account": a, "person": "service account", "department": "IT operations", "status": "active", "last_login": "2027-06-29"} for a in ("svc-backup", "svc-erp-sync")]
    return rows


def leavers():
    return [{"person": p, "leaving_date": d.isoformat(), "department": DEPARTMENTS[STAFF_PEOPLE.index(p) % len(DEPARTMENTS)]} for p, d, _ in LEAVERS]


def backup_log():
    rows = []
    tests = {D(2027, 1, 29): ("ERP database", "passed"), D(2027, 2, 26): ("ERP database", "passed"), D(2027, 3, 26): ("ERP database", "failed"),
             D(2027, 4, 2): ("ERP database", "passed"), D(2027, 4, 30): ("File server", "passed"), D(2027, 5, 28): ("ERP database", "passed"),
             D(2027, 6, 25): ("File server", "passed"), D(2027, 7, 2): ("ERP database", "passed")}
    d = D(2027, 1, 1)
    r = random.Random(27002)
    while d <= D(2027, 7, 3):
        for system in ("ERP database", "File server"):
            ok = r.random() > 0.04
            t = tests.get(d)
            row = {"date": d.isoformat(), "system": system, "job": "nightly backup" if system == "ERP database" else "weekly backup",
                   "result": "ok" if ok else "failed", "restore_test": "no", "restore_result": ""}
            if t and t[0] == system:
                row.update(restore_test="yes", restore_result=t[1])
            rows.append(row)
        d += datetime.timedelta(days=1)
    return rows


SEVERITIES = ["Low", "Medium", "High", "Critical"]
SUMMARIES = ["Phishing mail reported by an employee", "Laptop lost on a business trip", "ERP login failures from an unknown address", "USB stick found in the plant",
             "Customer portal unavailable for two hours", "Malware alert on a laptop", "Wrong recipient on an order confirmation", "Supplier portal password shared by mail",
             "Door badge not returned by a leaver", "Backup job failed twice in a row", "Printer spooler exploit alert", "Unapproved cloud storage found in sales"]


def incidents():
    r = random.Random(27003)
    rows = []
    for n in range(1, 25):
        opened = D(2027, 1, 4) + datetime.timedelta(days=int(n * 7.3) + r.randint(0, 3))
        sev = SEVERITIES[r.choices(range(4), [4, 5, 3, 1])[0]]
        due = opened + datetime.timedelta(days={"Low": 45, "Medium": 30, "High": 14, "Critical": 5}[sev] + r.randint(0, 6))
        closed = r.random() < 0.65
        closed_on = (opened + datetime.timedelta(days=r.randint(1, 50))) if closed else None
        rows.append({"id": f"INC-{n:03d}", "opened": opened.isoformat(), "severity": sev, "status": "closed" if closed else "open", "due": due.isoformat(),
                     "closed": closed_on.isoformat() if closed_on else "", "summary": SUMMARIES[(n * 5) % len(SUMMARIES)]})
    return rows


SUPPLIER_EXTRA = [("Telco Verde S.p.A.", "internet and telephony"), ("SecureShred S.r.l.", "disposal of confidential paper"),
                  ("Insieme Consulting S.r.l.", "ISMS consultancy"), ("Mobilfleet S.r.l.", "company vehicles and tracking")]
LAST_REVIEW = [D(2026, 3, 18), D(2027, 2, 9), D(2025, 11, 20), D(2026, 8, 4), D(2026, 6, 30), D(2027, 1, 21), D(2026, 5, 12), D(2026, 12, 2)]


def supplier_reviews():
    sup = list(P.SUPPLIERS) + SUPPLIER_EXTRA
    return [{"supplier": n, "service": w, "last_review": LAST_REVIEW[i].isoformat(), "reviewer": P.ORG[(i + 3) % len(P.ORG)][1]} for i, (n, w) in enumerate(sup)]


def _csv(rows):
    if not rows:
        return ""
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def write_all(root):
    folder = os.path.join(str(root), FOLDER.lstrip("/"))
    os.makedirs(folder, exist_ok=True)
    for key, rows in (("accounts", accounts()), ("leavers", leavers()), ("backup", backup_log()), ("incidents", incidents()), ("suppliers", supplier_reviews())):
        with open(os.path.join(folder, FILES[key]), "w", encoding="utf-8") as f:
            f.write(_csv(rows))


# ---- the expected figures, from the lists (apart from the CSV reading of the tools) ----
def parse(s):
    return D.fromisoformat(s)


def expected_leaver_accounts(as_of):
    gone = {r["person"] for r in leavers() if parse(r["leaving_date"]) <= as_of}
    left = {r["person"]: r["leaving_date"] for r in leavers()}
    return [{"account": a["account"], "person": a["person"], "leaving_date": left[a["person"]]} for a in accounts() if a["person"] in gone and a["status"] == "active"]


def expected_restore_tests(start, end):
    return [{"date": r["date"], "system": r["system"], "result": r["restore_result"]} for r in backup_log() if r["restore_test"] == "yes" and start <= parse(r["date"]) <= end]


def expected_incidents(start, end, as_of):
    inside = [r for r in incidents() if start <= parse(r["opened"]) <= end]
    per = {s: sum(1 for r in inside if r["severity"] == s) for s in SEVERITIES}
    late = [r["id"] for r in inside if r["status"] == "open" and parse(r["due"]) < as_of]
    late_by = {s: sum(1 for r in inside if r["status"] == "open" and parse(r["due"]) < as_of and r["severity"] == s) for s in SEVERITIES}
    return per, late, late_by


def months_between(a, b):
    return (b.year - a.year) * 12 + (b.month - a.month) - (1 if b.day < a.day else 0)


def expected_overdue_suppliers(as_of, months):
    """A review is overdue when the last review is more than `months` months before `as_of`."""
    return [{"supplier": r["supplier"], "last_review": r["last_review"], "months": months_between(parse(r["last_review"]), as_of)}
            for r in supplier_reviews() if _add_months(parse(r["last_review"]), months) < as_of]


def _add_months(d, n):
    import calendar
    y, m = divmod(d.month - 1 + n, 12)
    return D(d.year + y, m + 1, min(d.day, calendar.monthrange(d.year + y, m + 1)[1]))

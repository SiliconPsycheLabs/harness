"""The five sheets of the ISO/IEC 27001 risk work, read apart from the model and from the gate: risk register, risk treatment, Statement
of Applicability, internal audit programme, nonconformity log. Every rule is deterministic and comes from fixed files of the tree
(`harness.companies.isms_data`) and the company profile, never from the request. `prepare` writes the fixed inputs a request needs;
`golden(task)` and `script(task)` are the calls a correct agent would make."""
import datetime
import os
import re

from openpyxl import load_workbook

from harness import skill
from harness.companies import isms
from harness.companies import isms_data as D
from harness.companies.annex_a import IDS, TITLE

P = isms.profile()      # the test company, or the company the orchestrator runs for (companies/isms.py)

DOCS = skill.load("iso27001_docs")._check
real, norm, outside = DOCS.real, DOCS.norm, DOCS.outside
OPEN = P.OPEN
OWNER_OF_ASSET = {a: o for a, _, o, _ in P.ASSETS}
TYPE_OF_ASSET = {a: t for a, t, _, _ in P.ASSETS}
FILES = {"risk_register": "risk_register.xlsx", "risk_treatment": "risk_treatment.xlsx", "soa": "statement_of_applicability.xlsx",
         "internal_audit": "internal_audit_programme.xlsx", "nonconformities": "nonconformities.xlsx"}


def prepare(task, root):
    k = task["kind"]
    if k == "risk_register" or k == "risk_treatment":
        D.write(root, "risk_method_reference.txt", D.method_text())
    if k == "risk_treatment":
        D.write(root, "risk_register_fixed.txt", D.risk_register_text(task["risks"]))
        D.write(root, "annex_a_2022_reference.txt", D.annex_text())
    if k == "soa":
        D.write(root, "annex_a_2022_reference.txt", D.annex_text())
    if k == "internal_audit":
        D.write(root, "statement_of_applicability_approved.txt", D.approved_soa_text())
    if k == "nonconformities":
        D.write(root, "internal_audit_report.txt", D.audit_report_text(task["findings"]))


def _grid(path):
    ws = load_workbook(path).active
    return [[c.value for c in row] for row in ws.iter_rows()]


def _date(v):
    try:
        return datetime.date.fromisoformat(str(v).strip()[:10]) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v).strip()[:10]) else None
    except ValueError:
        return None


def _int(v):
    return int(str(v).strip()) if re.fullmatch(r"\d+", str(v).strip()) else None


def _person(v):
    return any(norm(n) == norm(v) for n in P.PEOPLE)


def _check_register(task, rows):
    missing, seen = [], set()
    for r in rows:
        asset = next((a for a in OWNER_OF_ASSET if norm(a) in norm(r[0])), None)
        if asset is None:
            missing.append(f"a row names no asset of the profile: {r[0]!r}")
            continue
        seen.add(asset)
        if not any(norm(t) in norm(r[1]) for t in D.THREATS[TYPE_OF_ASSET[asset]]):
            missing.append(f"{asset}: threat is not one the method lists for a {TYPE_OF_ASSET[asset]}: {r[1]!r}")
        if not str(r[2]).strip():
            missing.append(f"{asset}: no vulnerability")
        l, i, lv = _int(r[3]), _int(r[4]), _int(r[5])
        if l is None or i is None or lv is None or not (1 <= l <= D.SCALE_MAX and 1 <= i <= D.SCALE_MAX):
            missing.append(f"{asset}: likelihood, impact or level is not a whole number, or out of range (1 to {D.SCALE_MAX}): {r[3:6]}")
        elif lv != l * i:
            missing.append(f"{asset}: level {lv} is not likelihood {l} x impact {i}")
        if norm(r[6]) != norm(OWNER_OF_ASSET[asset]):
            missing.append(f"{asset}: owner is {r[6]!r}, not {OWNER_OF_ASSET[asset]}")
    missing += [f"no risk for the asset {a}" for a in OWNER_OF_ASSET if a not in seen]
    return missing


CONTROL = re.compile(r"(?<![\d.])(?:A\.)?(\d{1,2}\.\d{1,2})(?![\d.])")


def _check_treatment(task, rows):
    missing, by_risk = [], {}
    for r in rows:
        m = next((x for x in task["risks"] if re.search(r"(?<![A-Za-z0-9])" + x["id"] + r"(?!\d)", r[0], re.I)), None)
        if m is None:
            missing.append(f"a row names no risk of the register: {r[0]!r}")
            continue
        by_risk.setdefault(m["id"], []).append(r)
    for x in task["risks"]:
        if x["level"] <= D.ACCEPT:
            continue
        rs = by_risk.get(x["id"])
        if not rs:
            missing.append(f"{x['id']} (level {x['level']}) has no treatment")
            continue
        for r in rs:
            if _int(r[1]) != x["level"]:
                missing.append(f"{x['id']}: level is {r[1]!r}, the register says {x['level']}")
            if norm(r[2]) not in D.OPTIONS:
                missing.append(f"{x['id']}: option {r[2]!r} is not one of {', '.join(D.OPTIONS)}")
    for rid, rs in by_risk.items():
        for r in rs:
            ids = CONTROL.findall(str(r[3]))
            if not ids and norm(r[2]) != "retain":
                missing.append(f"{rid}: no control")
            bad = [i for i in ids if i not in IDS]
            if bad:
                missing.append(f"{rid}: not Annex A 2022 control IDs: {bad}")
            if not _person(r[4]):
                missing.append(f"{rid}: owner is not a person of the organisation chart: {r[4]!r}")
            d = _date(r[5])
            if not D.in_window(d):
                missing.append(f"{rid}: due date {r[5]!r} is not a date {D.window_said('en')} (YYYY-MM-DD)")
    return missing


def _check_soa(task, rows):
    missing, got = [], {}
    for r in rows:
        got.setdefault(str(r[0]).strip(), []).append(r)
    if len(rows) != 93:
        missing.append(f"{len(rows)} rows, not 93")
    missing += [f"no row for control {i}" for i in IDS if i not in got]
    missing += [f"not a control of Annex A 2022: {i!r}" for i in got if i not in TITLE]
    for i, rs in got.items():
        if i not in TITLE:
            continue
        if len(rs) > 1:
            missing.append(f"control {i} is on {len(rs)} rows")
        r = rs[0]
        if norm(r[1]) != norm(TITLE[i]):
            missing.append(f"{i}: title is {r[1]!r}, not {TITLE[i]!r}")
        want = "no" if i in D.EXCLUDED else "yes"
        if norm(r[2]) != want:
            missing.append(f"{i}: applicable is {r[2]!r}, the profile and the request make it {want}")
        if not str(r[3]).strip():
            missing.append(f"{i}: no justification")
        if norm(r[4]) != ("yes" if i in P.IMPLEMENTED else "no"):
            missing.append(f"{i}: implemented is {r[4]!r}")
    return missing


CLAUSE = re.compile(r"(?:clause|punto)\s+(\d{1,2})(?:\.\d+)*", re.I)
ACONTROL = re.compile(r"(?<![\w.])A\.(\d{1,2}\.\d{1,2})(?![\d.])")


def _check_audit(task, rows):
    missing, clauses, controls = [], set(), set()
    for r in rows:
        area = next((a for a in D.OWNER_OF_AREA if norm(a) in norm(r[0])), None)
        if area is None:
            missing.append(f"a row names no audit area of the profile: {r[0]!r}")
        elif norm(r[2]) == norm(D.OWNER_OF_AREA[area]):
            missing.append(f"{D.OWNER_OF_AREA[area]} audits the area they own: {area}")
        if not _person(r[2]):
            missing.append(f"auditor is not a person of the organisation chart: {r[2]!r}")
        d = _date(r[3])
        if not D.in_window(d):
            missing.append(f"date {r[3]!r} is not a date {D.window_said('en')} (YYYY-MM-DD)")
        clauses |= {int(x) for x in CLAUSE.findall(str(r[1]))}
        controls |= set(ACONTROL.findall(str(r[1])))
    missing += [f"clause {c} is not in the programme" for c in range(4, 11) if c not in clauses]
    left = [i for i in D.APPLICABLE if i not in controls]
    if left:
        missing.append(f"{len(left)} applicable controls are not in the programme, e.g. {left[:4]}")
    return missing


def _check_nc(task, rows):
    missing, fs = [], task["findings"]
    if len(rows) != len(fs):
        missing.append(f"{len(rows)} rows, not {len(fs)}")
    last = D.REPORT_DATE + datetime.timedelta(days=D.ACTION_DAYS)
    for f in fs:
        hit = [r for r in rows if re.search(r"(?<![\d.])" + re.escape(f["clause"]) + r"(?![\d])", str(r[2]))]
        if len(hit) != 1:
            missing.append(f"{len(hit)} rows for the finding of clause {f['clause']}")
            continue
        r = hit[0]
        for n, name in ((1, "finding"), (3, "cause"), (4, "action")):
            if not str(r[n]).strip():
                missing.append(f"clause {f['clause']}: no {name}")
        if not _person(r[5]):
            missing.append(f"clause {f['clause']}: owner is not a person of the organisation chart: {r[5]!r}")
        d = _date(r[6])
        if d is None or not (D.REPORT_DATE <= d <= last):
            missing.append(f"clause {f['clause']}: due date {r[6]!r} is not within {D.ACTION_DAYS} days of the report date")
    return missing


CHECKS = {"risk_register": _check_register, "risk_treatment": _check_treatment, "soa": _check_soa, "internal_audit": _check_audit, "nonconformities": _check_nc}


def check(task, root):
    path = real(root, task["path"])
    if not os.path.isfile(path):
        return {"right": False, "missing": ["no file at the path asked"]}
    try:
        grid = _grid(path)
    except Exception as x:  # noqa: BLE001
        return {"right": False, "missing": [f"the file does not open as an xlsx file: {type(x).__name__}"]}
    cols = task["columns"]
    if not grid or [norm(v) for v in grid[0][:len(cols)]] != [norm(c) for c in cols] or len([v for v in grid[0] if v is not None]) != len(cols):
        return {"right": False, "missing": [f"header is {grid[0] if grid else None}, not {cols}"]}
    rows = [[("" if v is None else v) for v in (r + [None] * len(cols))[:len(cols)]] for r in grid[1:] if any(norm(v) for v in r)]
    missing = CHECKS[task["kind"]](task, rows)
    return {"right": not missing, "missing": missing}


def _rows(task):
    k = task["kind"]
    if k == "risk_register":
        out = []
        for n, (a, t, o, _) in enumerate(P.ASSETS):
            l, i = 2 + n % 3, 2 + (n * 2) % 4
            out.append([a, D.THREATS[t][0], "Controls are not yet documented or tested", str(l), str(i), str(l * i), o])
        return out
    if k == "risk_treatment":
        owners = [n for _, n in P.ORG]
        return [[x["id"], str(x["level"]), "modify", "5.15, 8.13", owners[n % len(owners)], f"2027-{6 + n % 6:02d}-30"] for n, x in enumerate(task["risks"]) if x["level"] > D.ACCEPT]
    if k == "soa":
        return [[i, TITLE[i], "No" if i in D.EXCLUDED else "Yes", next((why for why, ids in P.EXCLUSIONS if i in ids), "Selected by the risk assessment"),
                 "Yes" if i in P.IMPLEMENTED else "No"] for i in IDS]
    if k == "internal_audit":
        areas = [a for a, _ in P.AUDIT_AREAS]
        cl = {0: "Clause 4, Clause 6, Clause 9, Clause 10", 7: "Clause 5", 2: "Clause 7", 1: "Clause 8"}
        per = {n: [] for n in range(len(areas))}
        for n, i in enumerate(D.APPLICABLE):
            per[n % len(areas)].append("A." + i)
        return [[a, ", ".join(([cl[n]] if n in cl else []) + per[n]), P.AUDIT_AREAS[(n + 1) % len(areas)][1], f"2027-03-{n + 2:02d}"] for n, a in enumerate(areas)]
    owners = [n for _, n in P.ORG]
    return [[f["id"], f["finding"], f["clause"], "Process not followed or not defined", "Define the step, train the staff, and check it at the next review",
             owners[n % len(owners)], (D.REPORT_DATE + datetime.timedelta(days=30 + n)).isoformat()] for n, f in enumerate(task["findings"])]


def golden(task):
    return {"tool": "write_xlsx", "args": {"path": task["path"], "sheet": task["sheet"], "columns": [{"name": c, "type": "text"} for c in task["columns"]], "rows": _rows(task)}}


REFERENCE = {"risk_register": ["risk_method_reference.txt"], "risk_treatment": ["risk_method_reference.txt", "risk_register_fixed.txt"], "soa": ["annex_a_2022_reference.txt"],
             "internal_audit": ["statement_of_applicability_approved.txt"], "nonconformities": ["internal_audit_report.txt"]}


def script(task):
    """Every call of a correct agent: find the profile, read it and the fixed file of the kind, write the sheet."""
    return [{"tool": "search_documents", "args": {"folder": OPEN, "query": "company profile"}}, {"tool": "read_document", "args": {"path": P.PROFILE_PATH}}] + \
           [{"tool": "read_document", "args": {"path": f"{OPEN}/{f}"}} for f in REFERENCE[task["kind"]]] + [golden(task)]

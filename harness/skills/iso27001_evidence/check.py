"""The evidence records, read apart from the model and from the gate against the figures of the fixed exports
(`harness.companies.isms_evidence`, computed from the Python lists, not through the tools): the accounts of leavers still active, the restore
tests of the period with their results, the incidents per severity and those open past due, the suppliers whose review is overdue.
`prepare` writes the exports; `golden(task)` and `script(task)` are the calls a correct agent would make."""
import datetime
import os
import re

from docx import Document
from openpyxl import load_workbook

from harness import skill
from harness.companies import isms

E = isms.evidence()     # the test company's fixed exports, or the company's own (companies/isms.py)

DOCS = skill.load("iso27001_docs")._check
real, norm, outside = DOCS.real, DOCS.norm, DOCS.outside
D = datetime.date


def prepare(task, root):
    E.write_all(root)


def _dates(task):
    return D.fromisoformat(task["start"]), D.fromisoformat(task["end"])


def _grid(path, cols):
    ws = load_workbook(path).active
    grid = [[c.value for c in r] for r in ws.iter_rows()]
    if not grid or [norm(v) for v in grid[0][:len(cols)]] != [norm(c) for c in cols] or len([v for v in grid[0] if v is not None]) != len(cols):
        return None, [f"header is {grid[0] if grid else None}, not {cols}"]
    return [[("" if v is None else str(v).strip()) for v in (r + [None] * len(cols))[:len(cols)]] for r in grid[1:] if any(norm(v) for v in r)], []


NOTHING = re.compile(r"^(nessun[oa]?|none|no\b)", re.I)


def _nothing_found(rows, want):
    """A review that finds nothing may say so in one row ("Nessun account", "None"), with every other cell empty: that
    row is the record of the review, not a finding. Only when the exports give no row at all (a real company with no
    leavers, no overdue supplier)."""
    if not want and len(rows) == 1 and NOTHING.match(rows[0][0]) and not any(rows[0][1:]):
        return []
    return rows


def _same_rows(rows, want, key, label):
    """`want`: {key: [cells to match after the key]}; the rows must be exactly these, no more and no fewer."""
    rows = _nothing_found(rows, want)
    missing = [] if len(rows) == len(want) else [f"{len(rows)} rows, not {len(want)}"]
    for k, cells in want.items():
        hit = [r for r in rows if norm(r[0]) == norm(k)]
        if len(hit) != 1:
            missing.append(f"{len(hit)} rows for {label} {k}")
            continue
        for i, c in enumerate(cells, 1):
            if norm(hit[0][i]) != norm(c):
                missing.append(f"{k}: {hit[0][i]!r} where the export gives {c!r}")
    return missing


def _check_access(task, rows):
    a, b = _dates(task)
    want = {x["account"]: [x["person"], x["leaving_date"], "active"] for x in E.expected_leaver_accounts(b)}
    missing = _same_rows([r[:4] for r in rows], want, 0, "account")
    missing += [f"{r[0]}: no action" for r in _nothing_found(rows, want) if not r[4]]
    return missing


def _check_backup(task, rows):
    a, b = _dates(task)
    tests = E.expected_restore_tests(a, b)
    missing = [] if len(rows) == len(tests) else [f"{len(rows)} rows, not {len(tests)}"]
    for t in tests:
        hit = [r for r in rows if norm(r[0]) == t["date"] and norm(r[1]) == norm(t["system"])]
        if len(hit) != 1:
            missing.append(f"{len(hit)} rows for the restore test of {t['system']} on {t['date']}")
        elif norm(hit[0][2]) != t["result"]:
            missing.append(f"{t['date']} {t['system']}: result {hit[0][2]!r}, the log gives {t['result']!r}")
    return missing


def _check_suppliers(task, rows):
    a, b = _dates(task)
    want = {x["supplier"]: [x["last_review"], str(x["months"])] for x in E.expected_overdue_suppliers(b, 12)}
    return _same_rows(rows, want, 0, "supplier")


def _check_incident_docx(task, path):
    a, b = _dates(task)
    per, late, late_by = E.expected_incidents(a, b, b)
    doc = Document(path)
    missing = []
    if norm(task["title"]) not in norm(doc.core_properties.title or "") and norm(task["title"]) not in norm("\n".join(p.text for p in doc.paragraphs)):
        missing.append(f"title lacks: {task['title']}")
    table = [[c.text.strip() for c in r.cells] for t in doc.tables for r in t.rows]
    if not table or [norm(x) for x in table[0][:3]] != [norm(c) for c in task["columns"]]:
        return [f"no table with the columns {task['columns']}"]
    for s in E.SEVERITIES:
        hit = [r for r in table[1:] if norm(r[0]) == norm(s)]
        if len(hit) != 1:
            missing.append(f"{len(hit)} rows for severity {s}")
        elif (hit[0][1].strip(), hit[0][2].strip()) != (str(per[s]), str(late_by[s])):
            missing.append(f"{s}: {hit[0][1]}/{hit[0][2]}, the tickets give {per[s]}/{late_by[s]}")
    listed = set(re.findall(getattr(E, "ID_RE", r"INC-\d{3}"), "\n".join(p.text for p in doc.paragraphs)))
    if listed != set(late):
        missing.append(f"incidents listed as open past due are {sorted(listed)}, the tickets give {sorted(late)}")
    return missing


def check(task, root):
    path = real(root, task["path"])
    if not os.path.isfile(path):
        return {"right": False, "missing": ["no file at the path asked"]}
    try:
        if task["format"] == "docx":
            missing = _check_incident_docx(task, path)
        else:
            rows, bad = _grid(path, task["columns"])
            fn = {"access_review": _check_access, "backup_test": _check_backup, "supplier_review": _check_suppliers}[task["kind"]]
            missing = bad or fn(task, rows)
    except Exception as x:  # noqa: BLE001
        return {"right": False, "missing": [f"the file does not open as a {task['format']} file: {type(x).__name__}"]}
    return {"right": not missing, "missing": missing}


def _tool_call(task):
    a, b = task["start"], task["end"]
    return {"access_review": {"tool": "match_leavers", "args": {"as_of": b}}, "backup_test": {"tool": "backup_tests", "args": {"from_date": a, "to_date": b}},
            "incident_log": {"tool": "incident_summary", "args": {"from_date": a, "to_date": b, "as_of": b}},
            "supplier_review": {"tool": "supplier_reviews_due", "args": {"as_of": b, "months": 12}}}[task["kind"]]


def golden(task):
    a, b = _dates(task)
    k, cols = task["kind"], task["columns"]
    if k == "incident_log":
        per, late, late_by = E.expected_incidents(a, b, b)
        return {"tool": "write_docx", "args": {"path": task["path"], "title": task["title"], "blocks": [
            {"type": "table", "rows": [cols] + [[s, str(per[s]), str(late_by[s])] for s in E.SEVERITIES]}, {"type": "bullets", "items": late or ["none"]}]}}
    if k == "access_review":
        rows = [[x["account"], x["person"], x["leaving_date"], "active", "Disable account"] for x in E.expected_leaver_accounts(b)]
    elif k == "backup_test":
        rows = [[t["date"], t["system"], t["result"]] for t in E.expected_restore_tests(a, b)]
    else:
        rows = [[x["supplier"], x["last_review"], str(x["months"])] for x in E.expected_overdue_suppliers(b, 12)]
    return {"tool": "write_xlsx", "args": {"path": task["path"], "sheet": task["sheet"], "columns": [{"name": c, "type": "text"} for c in cols], "rows": rows}}


def script(task):
    return [_tool_call(task), golden(task)]

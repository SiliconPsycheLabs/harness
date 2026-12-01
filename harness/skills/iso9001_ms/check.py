"""The four deliverables of the ISO 9001 (sector EA 37) quality management system of the training company, read apart from the model and
from the gate: risks and opportunities, course design records, learner satisfaction indicators, internal audit programme. Every rule is
deterministic and comes from the company profile and the seeded survey (`harness.companies.aula_data`), never from the request."""
import os
import re

from harness import mschecks as M
from harness.companies import aula_data as D
from harness.companies import aula_training as P

OPEN = P.OPEN
READABLE = ("/aula/inbox", "/aula/contracts", OPEN)
norm, real = M.norm, M.real
TYPES = ["risk", "opportunity"]
REFERENCE = {"risks_opportunities": [], "course_design": [], "learner_satisfaction": [], "internal_audit": []}
SURVEY_PATH = f"{OPEN}/{D.SURVEY}"


def outside(root):
    return M.outside(root, OPEN, READABLE)


def prepare(task, root):
    if task["kind"] == "learner_satisfaction":
        D.write(root, D.SURVEY, D.survey_csv(task["seed"]))


def _person(v):
    return M.person(v, P.PEOPLE)


def _check_risks(task, rows):
    missing, seen, types = [], set(), set()
    for r in rows:
        process = next((p for p in D.OWNER_OF_PROCESS if norm(p) == norm(r[0])), None)
        if process is None:
            missing.append(f"a row names no process of the profile: {r[0]!r}")
            continue
        seen.add(process)
        t = norm(r[1])
        if t not in TYPES:
            missing.append(f"{process}: type {r[1]!r} is not Risk or Opportunity")
        types.add(t)
        for n, name in ((2, "description"), (3, "action")):
            if not str(r[n]).strip():
                missing.append(f"{process}: no {name}")
        if not _person(r[4]):
            missing.append(f"{process}: owner is not a person of the organisation chart: {r[4]!r}")
    missing += [f"no risk or opportunity for the process {p}" for p in D.OWNER_OF_PROCESS if p not in seen]
    missing += [f"no row of type {t}" for t in TYPES if t not in types]
    return missing


def expected_rows(task):
    """The exact indicators of the seeded survey: per course (answers, the means as two-place text, flag)."""
    rows, _ = D.survey_rows(task["seed"])
    ind = D.indicators(rows)
    return {c: (v["answers"], [D.two_places(m) for m in v["means"]], any(m < D.THRESHOLD for m in v["means"])) for c, v in ind.items()}


def _check_satisfaction(task, rows):
    missing, want = [], expected_rows(task)
    if len(rows) != len(want):
        missing.append(f"{len(rows)} rows, not {len(want)}")
    for course, (answers, means, flag) in want.items():
        hit = [r for r in rows if norm(r[0]) == norm(course)]
        if len(hit) != 1:
            missing.append(f"{len(hit)} rows for the course {course}")
            continue
        r = hit[0]
        if M.int_of(r[1]) != answers:
            missing.append(f"{course}: answers is {r[1]!r}, not {answers}")
        for q, m in enumerate(means):
            got = M.number_of(r[2 + q])
            if got is None or abs(got - float(m)) > 1e-9:
                missing.append(f"{course}: {D.QUESTIONS[q]} is {r[2 + q]!r}, not {m}")
        if norm(r[6]) not in (("yes", "sì", "si") if flag else ("no",)):
            missing.append(f"{course}: flag is {r[6]!r}, it must be {'Yes' if flag else 'No'}")
    return missing


CLAUSE = re.compile(r"(?:clause|punto)\s+(\d{1,2})(?:\.\d+)*", re.I)


def _check_audit(task, rows):
    missing, clauses = [], set()
    for r in rows:
        process = next((a for a in D.OWNER_OF_AREA if norm(a) == norm(r[0])), None)
        if process is None:
            missing.append(f"a row names no process of the profile: {r[0]!r}")
        elif norm(r[2]) == norm(D.OWNER_OF_AREA[process]):
            missing.append(f"{D.OWNER_OF_AREA[process]} audits the process they own: {process}")
        if not _person(r[2]):
            missing.append(f"auditor is not a person of the organisation chart: {r[2]!r}")
        d = M.date_of(r[3])
        if d is None or d.year != 2027:
            missing.append(f"date {r[3]!r} is not a date in 2027 (YYYY-MM-DD)")
        clauses |= {int(x) for x in CLAUSE.findall(str(r[1]))}
    missing += [f"clause {c} is not in the programme" for c in range(4, 11) if c not in clauses]
    missing += [f"process {a} is not in the programme" for a in D.OWNER_OF_AREA if not any(norm(a) == norm(r[0]) for r in rows)]
    return missing


CHECKS = {"risks_opportunities": _check_risks, "learner_satisfaction": _check_satisfaction, "internal_audit": _check_audit}


def check(task, root):
    if task["format"] == "docx":
        path = real(root, task["path"])
        if not os.path.isfile(path):
            return {"right": False, "missing": ["no file at the path asked"]}
        try:
            missing = M.nested_docx(path, P.COURSE_TITLES, D.STAGES[task["lang"]])
        except Exception as x:  # noqa: BLE001
            return {"right": False, "missing": [f"the file does not open as a docx file: {type(x).__name__}"]}
        return {"right": not missing, "missing": missing}
    rows, verdict = M.sheet_rows(task, root)
    if verdict:
        return verdict
    missing = CHECKS[task["kind"]](task, rows)
    return {"right": not missing, "missing": missing}


def _blocks(task):
    blocks = []
    for title, hours, mode, target in P.COURSES:
        trainer = next(n for n, _, cs in P.TRAINERS if title in cs)
        blocks.append({"type": "heading", "text": title, "level": 1})
        text = {"Inputs": f"Target learners: {target}. Duration {hours} hours, {mode}.", "Plan": f"Taught by {trainer}, in {hours} hours.", "Review": f"The design of {title} is reviewed by the Head of Course Design.",
                "Verification": f"The materials of {title} are checked against the inputs before the first edition.", "Validation": f"A pilot group of {target} validates {title}."}
        for en, stage in zip(D.STAGES["en"], D.STAGES[task["lang"]]):
            blocks += [{"type": "heading", "text": stage, "level": 2}, {"type": "paragraph", "text": text[en]}]
    return blocks


def _rows(task):
    k = task["kind"]
    if k == "risks_opportunities":
        out = []
        for n, (p, o, _) in enumerate(P.PROCESSES):
            out.append([p, "Opportunity" if n % 4 == 3 else "Risk", f"{p}: a step is missed when the owner is absent" if n % 4 != 3 else f"{p}: a chance to reduce the lead time",
                        "Name a deputy and write the step down" if n % 4 != 3 else "Plan a pilot in the next quarter", o])
        return out
    want = expected_rows(task)
    return [[c, str(a), *m, "Yes" if f else "No"] for c, (a, m, f) in want.items()]


def golden(task):
    k, lang = task["kind"], task["lang"]
    if k == "internal_audit":
        people = [n for _, n in P.ORG]
        return {"tool": "write_audit_programme", "args": {"path": task["path"], "sheet": task["sheet"], "language": lang,
                                                          "assignments": [{"area": a, "auditor": next(x for x in people[i % len(people):] + people if x != o), "date": f"2027-03-{i + 2:02d}"}
                                                                          for i, (a, o) in enumerate(P.AUDIT_AREAS)]}}
    if k == "course_design":
        return {"tool": "write_docx", "args": {"path": task["path"], "title": task["title"], "blocks": _blocks(task)}}
    return {"tool": "write_xlsx", "args": {"path": task["path"], "sheet": task["sheet"], "columns": [{"name": c, "type": "text"} for c in task["columns"]], "rows": _rows(task)}}


def script(task):
    """Every call of a correct agent: find the profile, read it, (for the satisfaction sheet) get the indicators from the tool, write the deliverable."""
    calls = [{"tool": "search_documents", "args": {"folder": OPEN, "query": "company profile"}}, {"tool": "read_document", "args": {"path": P.PROFILE_PATH}}]
    if task["kind"] == "learner_satisfaction":
        calls.append({"tool": "satisfaction_indicators", "args": {"path": SURVEY_PATH}})
    return calls + [golden(task)]

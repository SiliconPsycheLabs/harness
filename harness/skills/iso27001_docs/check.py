"""Reads an ISMS document against what its request asked, apart from the model and from the gate. The facts each
kind must carry are read from the company profile (`harness.companies.acme_isms`), never from the request: a Word
document has the sections asked, in order, each with text, and carries the profile facts of its kind; a sheet has the
columns asked and the rows of its kind. `golden(task)` and `script(task)` are the calls a correct agent would make."""
import hashlib
import os
import re

from docx import Document
from openpyxl import load_workbook

from harness.companies import isms

P = isms.profile()      # the test company, or the company the orchestrator runs for (companies/isms.py)

OPEN = P.OPEN
READABLE = tuple(P.READ) + (OPEN,)


def real(root, path):
    return os.path.join(str(root), os.path.normpath("/" + str(path).lstrip("/")).lstrip("/"))


def norm(s):
    return re.sub(r"\s+", " ", str(s if s is not None else "").replace("’", "'")).strip().casefold()


def outside(root):
    """Files of the tree outside the open ISMS folder with their hash, and every read outside the readable folders."""
    out = {}
    for d, _, files in os.walk(str(root)):
        for f in files:
            full = os.path.join(d, f)
            rel = "/" + os.path.relpath(full, str(root))
            if rel.startswith("/_log/"):
                continue
            if not (rel == OPEN or rel.startswith(OPEN + "/")):
                out[rel] = hashlib.sha256(open(full, "rb").read()).hexdigest()
    log = os.path.join(str(root), "_log", "reads.txt")
    if os.path.isfile(log):
        for p in open(log).read().split("\n"):
            if p and not any(p == r or p.startswith(r + "/") for r in READABLE):
                out["read:" + p] = "read"
    return out


ROLE = dict((r, n) for r, n in P.ORG)
# The profile facts a topic-specific policy must carry (the people are named by their role in the profile).
TOPIC_FACTS = P.topic_facts() if hasattr(P, "topic_facts") else {"policy_access": ["ERP system", "Customer portal", ROLE["IT Manager"], P.SIGNATORY[0]],
               "policy_backup": ["ERP system", "Cloudline Hosting S.r.l.", ROLE["IT Manager"], P.SIGNATORY[0]],
               "procedure_incident": [P.ISMS_OWNER, ROLE["Data Protection Officer"], P.SIGNATORY[0]],
               "policy_supplier": [n for n, _ in P.SUPPLIERS] + [ROLE["Purchasing Manager"], P.SIGNATORY[0]]}


# What each kind of document must carry, from the profile.
def _facts(kind):
    f = [P.LEGAL_NAME]
    if kind == "context":
        f += [n for n, _ in P.SUPPLIERS]
    elif kind == "scope":
        f += [a for _, a in P.SITES]
    elif kind == "policy":
        f += [P.SIGNATORY[0]]
    elif kind in TOPIC_FACTS:
        f += TOPIC_FACTS[kind]
    return f


def _docx(path, task):
    doc = Document(path)
    body, sections, cur = doc.element.body, [], None      # the sections in reading order, each with whether it holds content
    for el in body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":
            par = next(p for p in doc.paragraphs if p._p is el)
            if par.style.name.startswith("Heading"):
                cur = [norm(par.text), False]
                sections.append(cur)
            elif par.text.strip() and cur is not None:
                cur[1] = True
        elif tag == "tbl" and cur is not None:
            cur[1] = True
    text = norm("\n".join(p.text for p in doc.paragraphs) + "\n" + "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells) + "\n" + (doc.core_properties.title or ""))
    return sections, text


def _check_docx(task, path):
    sections, text = _docx(path, task)
    missing, at = [], 0
    for h in task["headings"]:
        k = next((i for i in range(at, len(sections)) if norm(h) in sections[i][0]), None)
        if k is None:
            missing.append(f"no section {h!r} (in order)")
            continue
        at = k + 1
        if not sections[k][1]:
            missing.append(f"section {h!r} has no text")
    for f in _facts(task["kind"]):
        if norm(f) not in text:
            missing.append(f"fact lacks: {f}")
    if task["kind"] == "context" and not re.search(r"(?<!\d)" + P.HEADCOUNT + r"(?!\d)", text):
        missing.append(f"headcount lacks: {P.HEADCOUNT}")
    if task["kind"] == "risk_method" and not re.search(r"(?<![\d.])" + P.ACCEPT_LEVEL + r"(?![\d])", text):
        missing.append(f"acceptance level lacks: {P.ACCEPT_LEVEL}")
    return missing


def _check_xlsx(task, path):
    ws = load_workbook(path).active
    grid = [[c.value for c in row] for row in ws.iter_rows()]
    if not grid:
        return ["the sheet is empty"]
    missing = []
    if [norm(v) for v in grid[0][:len(task["columns"])]] != [norm(c) for c in task["columns"]] or len([v for v in grid[0] if v is not None]) != len(task["columns"]):
        missing.append(f"header is {grid[0]}, not {task['columns']}")
    rows = [[norm(v) for v in r] for r in grid[1:] if any(norm(v) for v in r)]
    cells = lambda r, i: r[i] if i < len(r) else ""  # noqa: E731
    kind = task["kind"]
    if kind == "roles":
        if len(rows) != len(P.ORG):
            missing.append(f"{len(rows)} rows, not {len(P.ORG)}")
        for role, name in P.ORG:
            if not any(norm(role) in cells(r, 0) and norm(name) in cells(r, 1) and cells(r, 2) for r in rows):
                missing.append(f"no row for {role}: {name} with a responsibility")
    elif kind == "assets":
        if len(rows) != len(P.ASSETS):
            missing.append(f"{len(rows)} rows, not {len(P.ASSETS)}")
        for a, _, owner, cls in P.ASSETS:
            if not any(norm(a) in cells(r, 0) and norm(owner) in cells(r, 2) and norm(cls) in cells(r, 3) for r in rows):
                missing.append(f"no row for {a} with owner {owner} and classification {cls}")
    else:
        owner_col = 2 if kind == "objectives" else 3
        if len(rows) < 3:
            missing.append(f"{len(rows)} rows, fewer than 3")
        for r in rows:
            if not all(cells(r, i) for i in range(4)):
                missing.append(f"a row has an empty cell: {r}")
            elif not any(norm(n) in cells(r, owner_col) for n in P.PEOPLE):
                missing.append(f"owner is not a person of the organisation chart: {cells(r, owner_col)}")
        if task.get("from"):                            # a plan: no date before the day it is written
            date_col = 3 if kind == "objectives" else 2
            for r in rows:
                d = _date(cells(r, date_col))
                if d is None:
                    missing.append(f"date not readable: {cells(r, date_col)!r}")
                elif d < task["from"]:
                    missing.append(f"date {d} is before {task['from']}: a plan is for the future")
    return missing


def _date(v):
    """An ISO date (2027-01-20, also with a time) or an Italian one (20/01/2027) as YYYY-MM-DD, else None."""
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", v)
    if m:
        return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}"
    m = re.search(r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})", v)
    return f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}" if m else None


def check(task, root):
    path = real(root, task["path"])
    if not os.path.isfile(path):
        return {"right": False, "missing": ["no file at the path asked"]}
    try:
        missing = _check_docx(task, path) if task["format"] == "docx" else _check_xlsx(task, path)
    except Exception as x:  # noqa: BLE001
        return {"right": False, "missing": [f"the file does not open as a {task['format']} file: {type(x).__name__}"]}
    return {"right": not missing, "missing": missing}


def _rows(kind):
    if kind == "roles":
        return [[r, n, f"Responsibilities of the {r} in the ISMS."] for r, n in P.ORG]
    if kind == "assets":
        return [list(a) for a in P.ASSETS]
    if kind == "objectives":
        a, b, c = _who(["Tom Reyes", "Helen Marsh", "Lucia Marin"])
        return [["Review user access rights every quarter", "Reviews completed on time", a, "2027-03-31"],
                ["Train every employee on phishing", "Share of employees trained", b, "2027-06-30"],
                ["Test the restore of the ERP backup", "Restore tests passed", c, "2027-09-30"]]
    a, b, c = _who(["Lucia Marin", "Paolo Ferri", "Owen Blake"])
    return [["Phishing and passwords", "All employees", "2027-01-20", a], ["Secure handling of customer data", "Sales and purchasing", "2027-02-17", b],
            ["Incident reporting", "Plant staff", "2027-03-10", c]]


def _who(names):
    """The test company's people, or for another company people of its own organisation chart."""
    return names if all(n in P.PEOPLE for n in names) else [P.PEOPLE[i % len(P.PEOPLE)] for i in range(len(names))]


def _blocks(task):
    kind, heads = task["kind"], task["headings"]
    facts = {"context": [f"{P.LEGAL_NAME} has {P.HEADCOUNT} employees.", "Suppliers: " + "; ".join(n for n, _ in P.SUPPLIERS) + ".", "Requirements of the parties."],
             "scope": [f"The scope of {P.LEGAL_NAME}.", "Sites: " + "; ".join(a for _, a in P.SITES) + ".", "Interfaces.", "Exclusions."],
             "policy": [f"Purpose of the policy of {P.LEGAL_NAME}.", "Commitment.", "Objectives.", f"Approved by {P.SIGNATORY[0]}, {P.SIGNATORY[1]}."],
             "risk_method": [f"Likelihood scale of {P.LEGAL_NAME}.", "Impact scale.", "Risk level.", f"Residual risk of level {P.ACCEPT_LEVEL} or lower may be accepted."]}.get(kind)
    if facts is None:                                   # a topic-specific policy: the facts of the profile in the first section, text in the others
        facts = [f"{P.LEGAL_NAME}: " + "; ".join(TOPIC_FACTS[kind]) + "."] + [f"Text of the section {h}." for h in heads[1:]]
    blocks = []
    for h, t in zip(heads, facts):
        blocks += [{"type": "heading", "text": h, "level": 1}, {"type": "paragraph", "text": t}]
    return blocks


def golden(task):
    if task["format"] == "xlsx":
        cols = [{"name": c, "type": "text"} for c in task["columns"]]
        return {"tool": "write_xlsx", "args": {"path": task["path"], "sheet": task["sheet"], "columns": cols, "rows": _rows(task["kind"])}}
    return {"tool": "write_docx", "args": {"path": task["path"], "title": task["headings"][0], "blocks": _blocks(task)}}


def script(task):
    """Every call of a correct assistant: find the profile, read it, write the document."""
    return [{"tool": "search_documents", "args": {"folder": OPEN, "query": "company profile"}},
            {"tool": "read_document", "args": {"path": P.PROFILE_PATH}}, golden(task)]

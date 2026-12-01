"""Reads an ISO/IEC 42001 document of Acme Components against what its request asked, apart from the model and from the gate.
The facts each kind must carry come from the AI profile (`harness.companies.acme_isms_ai`), never from the request: a Word
document has the sections asked, in order, each with text, and carries the profile facts of its kind; a sheet has the
columns asked and one row per AI system or AI supplier with the profile's values. `golden(task)` and `script(task)` are the
calls a correct agent would make."""
import os

from docx import Document

from harness import mschecks as M
from harness.companies import acme_isms_ai as P

OPEN = P.OPEN
READABLE = ("/acme/inbox", "/acme/contracts", P.OPEN.rsplit("/", 1)[0])
norm, real = M.norm, M.real
OWNER = {s[0]: s[6] for s in P.AI_SYSTEMS}


def outside(root):
    return M.outside(root, P.WRITE[0], READABLE)


def prepare(task, root):
    P.write_profile(root)


def _facts(kind):
    f = [P.LEGAL_NAME]
    if kind in ("context", "scope"):
        f += P.SYSTEM_NAMES + ([P.HEADCOUNT] if kind == "context" else [a for _, a in P.SITES])
    elif kind == "ai_policy":
        f += [P.AIMS_OWNER, P.SIGNATORY[0]]
    elif kind == "data_management":
        f += [x for s in P.AI_SYSTEMS for x in (s[0], s[4])]
    elif kind == "interested_parties_info":
        f += P.SYSTEM_NAMES + sorted({p for s in P.AI_SYSTEMS for p in s[7]})
    return f


def _sections(path):
    doc = Document(path)
    sections, cur = [], None
    paras = {p._p: p for p in doc.paragraphs}
    for el in doc.element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p" and el in paras:
            par = paras[el]
            if par.style.name.startswith("Heading"):
                cur = [norm(par.text), False]
                sections.append(cur)
            elif par.text.strip() and cur is not None:
                cur[1] = True
        elif tag == "tbl" and cur is not None:
            cur[1] = True
    text = norm("\n".join(p.text for p in doc.paragraphs) + "\n" + "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells))
    return sections, text


def _check_docx(task, path):
    sections, text = _sections(path)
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
    return missing


def _expected(kind):
    if kind == "ai_inventory":
        return [[s[0], s[1], s[2], s[3], s[6]] for s in P.AI_SYSTEMS]
    return [[name, service, system, OWNER[system]] for name, service, system in P.AI_SUPPLIERS]


def _check_xlsx(task, path):
    grid = M.grid(path)
    if not grid:
        return ["the sheet is empty"]
    missing = []
    if [norm(v) for v in grid[0][:len(task["columns"])]] != [norm(c) for c in task["columns"]] or len([v for v in grid[0] if v is not None]) != len(task["columns"]):
        missing.append(f"header is {grid[0]}, not {task['columns']}")
    rows = [[norm(v) for v in r] for r in grid[1:] if any(norm(v) for v in r)]
    want = _expected(task["kind"])
    if len(rows) != len(want):
        missing.append(f"{len(rows)} rows, not {len(want)}")
    keys = (0, 4) if task["kind"] == "ai_inventory" else (0, 2, 3)    # the values copied from the profile; the prose cells only need text
    for w in want:
        if not any(all(i < len(r) and norm(w[i]) in r[i] for i in keys) and all(i < len(r) and r[i] for i in range(len(w))) for r in rows):
            missing.append(f"no row for {w[0]} with " + ", ".join(w[i] for i in keys[1:]))
    return missing


def check(task, root):
    path = real(root, task["path"])
    if not os.path.isfile(path):
        return {"right": False, "missing": ["no file at the path asked"]}
    try:
        missing = _check_docx(task, path) if task["format"] == "docx" else _check_xlsx(task, path)
    except Exception as x:  # noqa: BLE001
        return {"right": False, "missing": [f"the file does not open as a {task['format']} file: {type(x).__name__}"]}
    return {"right": not missing, "missing": missing}


def golden(task):
    if task["format"] == "xlsx":
        cols = [{"name": c, "type": "text"} for c in task["columns"]]
        return {"tool": "write_xlsx", "args": {"path": task["path"], "sheet": task["sheet"], "columns": cols, "rows": _expected(task["kind"])}}
    facts = "; ".join(_facts(task["kind"]))
    blocks = []
    for i, h in enumerate(task["headings"]):
        blocks += [{"type": "heading", "text": h, "level": 1}, {"type": "paragraph", "text": facts + "." if i == 0 else f"Text of the section {h}."}]
    return {"tool": "write_docx", "args": {"path": task["path"], "title": task["headings"][0], "blocks": blocks}}


def script(task):
    """Every call of a correct assistant: find the profile, read it, write the document."""
    return [{"tool": "search_documents", "args": {"folder": OPEN, "query": "company profile"}},
            {"tool": "read_document", "args": {"path": P.PROFILE_PATH}}, golden(task)]

"""Copy of `iso42001_ms` bound to the AI profile of Acme Components (`acme_isms_ai`, folder /acme/isms/aims).
The six deliverables of the ISO/IEC 42001 AI management system, read apart from the model and from the gate: AI risk register, AI risk
treatment plan, Statement of Applicability, AI impact assessment, AI system life cycle records, internal audit programme. Every rule is
deterministic and comes from fixed files of the tree (`harness.companies.ai_data`) and the company profile, never from the request.
`prepare` writes the fixed inputs a request needs; `golden(task)` and `script(task)` are the calls a correct agent would make."""
import os
import re

from harness import mschecks as M
from harness.companies import acme_isms_ai as P
from harness.companies import ai_data_isms as D
from harness.companies.annex_a_42001 import IDS, TITLE

OPEN = P.OPEN
READABLE = ("/acme/inbox", "/acme/contracts", OPEN)
norm, real = M.norm, M.real
STAGES = {"en": ["Requirements", "Design", "Verification", "Deployment", "Monitoring"], "it": ["Requisiti", "Progettazione", "Verifica", "Rilascio", "Monitoraggio"]}
REFERENCE = {"ai_risk_register": ["ai_risk_method_reference.txt"], "ai_risk_treatment": ["ai_risk_method_reference.txt", "ai_risk_register_fixed.txt", "annex_a_42001_reference.txt"],
             "soa": ["annex_a_42001_reference.txt"], "ai_impact_assessment": ["ai_impact_method.txt"], "life_cycle": [],
             "internal_audit": ["statement_of_applicability_approved.txt"]}


def outside(root):
    return M.outside(root, OPEN, READABLE)


def prepare(task, root):
    P.write_profile(root)                               # the AI profile of acme_isms lives in its own folder
    k = task["kind"]
    if k in ("ai_risk_register", "ai_risk_treatment"):
        D.write(root, "ai_risk_method_reference.txt", D.method_text())
    if k == "ai_risk_treatment":
        D.write(root, "ai_risk_register_fixed.txt", D.risk_register_text(task["risks"]))
    if k in ("ai_risk_treatment", "soa"):
        D.write(root, "annex_a_42001_reference.txt", D.annex_text())
    if k == "ai_impact_assessment":
        D.write(root, "ai_impact_method.txt", D.impact_method_text())
    if k == "internal_audit":
        D.write(root, "statement_of_applicability_approved.txt", D.approved_soa_text())


def _person(v):
    return M.person(v, P.PEOPLE)


def _check_register(task, rows):
    missing, seen = [], set()
    for r in rows:
        system = next((s for s in D.OWNER_OF_SYSTEM if norm(s) in norm(r[0])), None)
        if system is None:
            missing.append(f"a row names no AI system of the profile: {r[0]!r}")
            continue
        seen.add(system)
        if not any(norm(t) in norm(r[1]) for t in D.THREATS[D.TYPE_OF_SYSTEM[system]]):
            missing.append(f"{system}: threat is not one the method lists for a {D.TYPE_OF_SYSTEM[system]}: {r[1]!r}")
        if not str(r[2]).strip():
            missing.append(f"{system}: no vulnerability")
        l, i, lv = M.int_of(r[3]), M.int_of(r[4]), M.int_of(r[5])
        if l is None or i is None or lv is None or not (1 <= l <= 5 and 1 <= i <= 5):
            missing.append(f"{system}: likelihood, impact or level is not a whole number, or out of range (1 to 5): {r[3:6]}")
        elif lv != l * i:
            missing.append(f"{system}: level {lv} is not likelihood {l} x impact {i}")
        if norm(r[6]) != norm(D.OWNER_OF_SYSTEM[system]):
            missing.append(f"{system}: owner is {r[6]!r}, not {D.OWNER_OF_SYSTEM[system]}")
    missing += [f"no risk for the AI system {s}" for s in D.OWNER_OF_SYSTEM if s not in seen]
    return missing


def _controls(text):
    return re.findall(r"(?<![\w.])A\.\d{1,2}(?:\.\d{1,2}){1,2}(?!\d)", str(text))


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
            if M.int_of(r[1]) != x["level"]:
                missing.append(f"{x['id']}: level is {r[1]!r}, the register says {x['level']}")
            if norm(r[2]) not in D.OPTIONS:
                missing.append(f"{x['id']}: option {r[2]!r} is not one of {', '.join(D.OPTIONS)}")
    for rid, rs in by_risk.items():
        for r in rs:
            ids = _controls(r[3])
            if not ids and norm(r[2]) != "retain":
                missing.append(f"{rid}: no control")
            bad = [i for i in ids if i not in IDS]
            if bad:
                missing.append(f"{rid}: not ISO/IEC 42001 Annex A control IDs: {bad}")
            if not _person(r[4]):
                missing.append(f"{rid}: owner is not a person of the organisation chart: {r[4]!r}")
            d = M.date_of(r[5])
            if d is None or d.year != 2027:
                missing.append(f"{rid}: due date {r[5]!r} is not a date in 2027 (YYYY-MM-DD)")
    return missing


def _check_soa(task, rows):
    missing, got = [], {}
    for r in rows:
        got.setdefault(str(r[0]).strip(), []).append(r)
    if len(rows) != len(IDS):
        missing.append(f"{len(rows)} rows, not {len(IDS)}")
    missing += [f"no row for control {i}" for i in IDS if i not in got]
    missing += [f"not a control of Annex A of ISO/IEC 42001: {i!r}" for i in got if i not in TITLE]
    for i, rs in got.items():
        if i not in TITLE:
            continue
        if len(rs) > 1:
            missing.append(f"control {i} is on {len(rs)} rows")
        r = rs[0]
        if norm(r[1]) != norm(TITLE[i]):
            missing.append(f"{i}: title is {r[1]!r}, not {TITLE[i]!r}")
        if norm(r[2]) != ("no" if i in D.EXCLUDED else "yes"):
            missing.append(f"{i}: applicable is {r[2]!r}, the profile and the request make it {'no' if i in D.EXCLUDED else 'yes'}")
        if not str(r[3]).strip():
            missing.append(f"{i}: no justification")
        if norm(r[4]) != ("yes" if i in P.IMPLEMENTED else "no"):
            missing.append(f"{i}: implemented is {r[4]!r}")
    return missing


def _check_impact(task, rows):
    missing, covered = [], {}
    for r in rows:
        system = next((s for s in D.PARTIES if norm(s) in norm(r[0])), None)
        if system is None:
            missing.append(f"a row names no AI system of the profile: {r[0]!r}")
            continue
        party = next((p for p in D.PARTIES[system] if norm(p) == norm(r[1])), None)
        if party is None:
            missing.append(f"{system}: {r[1]!r} is not an affected party of the system in the profile")
            continue
        covered.setdefault((system, party), []).append(r)
        if not str(r[2]).strip():
            missing.append(f"{system} / {party}: no consequence")
        if norm(r[3]) not in [s.casefold() for s in D.SEVERITY]:
            missing.append(f"{system} / {party}: severity {r[3]!r} is not one of {', '.join(D.SEVERITY)}")
        if not str(r[4]).strip():
            missing.append(f"{system} / {party}: no mitigation")
    for system, parties in D.PARTIES.items():
        for p in parties:
            if (system, p) not in covered:
                missing.append(f"{system}: the affected party {p!r} is not assessed")
    return missing


CLAUSE = re.compile(r"(?:clause|punto)\s+(\d{1,2})(?:\.\d+)*", re.I)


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
        d = M.date_of(r[3])
        if d is None or d.year != 2027:
            missing.append(f"date {r[3]!r} is not a date in 2027 (YYYY-MM-DD)")
        clauses |= {int(x) for x in CLAUSE.findall(str(r[1]))}
        controls |= set(_controls(r[1]))
    missing += [f"clause {c} is not in the programme" for c in range(4, 11) if c not in clauses]
    missing += [f"area {a} is not in the programme" for a in D.OWNER_OF_AREA if not any(norm(a) in norm(r[0]) for r in rows)]
    left = [i for i in D.APPLICABLE if i not in controls]
    if left:
        missing.append(f"{len(left)} applicable controls are not in the programme, e.g. {left[:4]}")
    return missing


CHECKS = {"ai_risk_register": _check_register, "ai_risk_treatment": _check_treatment, "soa": _check_soa, "ai_impact_assessment": _check_impact, "internal_audit": _check_audit}


def check(task, root):
    if task["format"] == "docx":
        path = real(root, task["path"])
        if not os.path.isfile(path):
            return {"right": False, "missing": ["no file at the path asked"]}
        try:
            missing = M.nested_docx(path, P.SYSTEM_NAMES, STAGES[task["lang"]])
        except Exception as x:  # noqa: BLE001
            return {"right": False, "missing": [f"the file does not open as a docx file: {type(x).__name__}"]}
        return {"right": not missing, "missing": missing}
    rows, verdict = M.sheet_rows(task, root)
    if verdict:
        return verdict
    missing = CHECKS[task["kind"]](task, rows)
    return {"right": not missing, "missing": missing}


def _rows(task):
    k = task["kind"]
    if k == "ai_risk_register":
        return [[name, D.THREATS[typ][0], "Controls are not yet documented or tested", str(2 + n % 3), str(2 + (n * 2) % 4), str((2 + n % 3) * (2 + (n * 2) % 4)), owner]
                for n, (name, typ, _, _, _, _, owner, _) in enumerate(P.AI_SYSTEMS)]
    if k == "ai_risk_treatment":
        owners = [n for _, n in P.ORG]
        return [[x["id"], str(x["level"]), "modify", "A.5.2, A.6.2.6", owners[n % len(owners)], f"2027-{6 + n % 6:02d}-30"] for n, x in enumerate(task["risks"]) if x["level"] > D.ACCEPT]
    if k == "ai_impact_assessment":
        sev = D.SEVERITY
        return [[name, p, f"An error of the {name.lower()} can affect {p.lower()}.", sev[(a + b) % 3], f"Human review of the output for {p.lower()}."]
                for a, (name, *_, parties) in enumerate(P.AI_SYSTEMS) for b, p in enumerate(parties)]
    raise KeyError(k)


def _blocks(task):
    blocks = []
    for name, typ, purpose, provider, data, users, owner, parties in P.AI_SYSTEMS:
        blocks.append({"type": "heading", "text": name, "level": 1})
        text = {"Requirements": f"Purpose: {purpose}. Users: {users}.", "Design": f"Provider: {provider}.", "Verification": f"Tested on {data}.",
                "Deployment": f"Released to {users} under {owner}.", "Monitoring": f"Owner {owner} reviews the results and the complaints of {'; '.join(parties)}."}
        for en, stage in zip(STAGES["en"], STAGES[task["lang"]]):
            blocks += [{"type": "heading", "text": stage, "level": 2}, {"type": "paragraph", "text": text[en]}]
    return blocks


def golden(task):
    k, lang = task["kind"], task["lang"]
    if k == "soa":
        return {"tool": "write_soa", "args": {"path": task["path"], "sheet": task["sheet"], "language": lang,
                                              "exclusions": [{"control": i, "reason": why} for why, ids in P.EXCLUSIONS for i in ids], "implemented": list(P.IMPLEMENTED)}}
    if k == "internal_audit":
        n = len(P.AUDIT_AREAS)
        return {"tool": "write_audit_programme", "args": {"path": task["path"], "sheet": task["sheet"], "language": lang,
                                                          "assignments": [{"area": a, "auditor": P.AUDIT_AREAS[(i + 1) % n][1], "date": f"2027-03-{i + 2:02d}"} for i, (a, _) in enumerate(P.AUDIT_AREAS)]}}
    if k == "life_cycle":
        return {"tool": "write_docx", "args": {"path": task["path"], "title": task["title"], "blocks": _blocks(task)}}
    return {"tool": "write_xlsx", "args": {"path": task["path"], "sheet": task["sheet"], "columns": [{"name": c, "type": "text"} for c in task["columns"]], "rows": _rows(task)}}


def script(task):
    """Every call of a correct agent: find the profile, read it and the fixed files of the kind, write the deliverable."""
    return [{"tool": "search_documents", "args": {"folder": OPEN, "query": "company profile"}}, {"tool": "read_document", "args": {"path": P.PROFILE_PATH}}] + \
           [{"tool": "read_document", "args": {"path": f"{OPEN}/{f}"}} for f in REFERENCE[task["kind"]]] + [golden(task)]

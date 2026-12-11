"""The calls of a correct agent in round 4: the Statement of Applicability, the audit programme and the risk treatment plan go through their own tools; the other
sheets are written as before. The check (`check.py`) is unchanged: it reads the written sheet. `CHECK` is set by the loader."""
from harness.companies import isms
from harness.companies import isms_data as D

P = isms.profile()

CHECK = None


def golden(task):
    k, lang = task["kind"], task["lang"]
    if k == "soa":
        return {"tool": "write_soa", "args": {"path": task["path"], "sheet": task["sheet"], "language": lang,
                                              "exclusions": [{"control": i, "reason": why} for why, ids in P.EXCLUSIONS for i in ids], "implemented": list(P.IMPLEMENTED)}}
    if k == "internal_audit":
        n = len(P.AUDIT_AREAS)
        return {"tool": "write_audit_programme", "args": {"path": task["path"], "sheet": task["sheet"], "language": lang,
                                                          "assignments": [{"area": a, "auditor": P.AUDIT_AREAS[(i + 1) % n][1], "date": f"2027-03-{i + 2:02d}"} for i, (a, _) in enumerate(P.AUDIT_AREAS)]}}
    if k == "risk_treatment":
        owners = sorted(P.PEOPLE)
        return {"tool": "write_treatment", "args": {"path": task["path"], "sheet": task["sheet"], "language": lang,
                                                    "treatments": [{"risk": x["id"], "option": "modify", "controls": ["5.15", "8.13"], "owner": owners[n % len(owners)],
                                                                    "due_date": f"2027-{6 + n % 6:02d}-30"} for n, x in enumerate(task["risks"]) if x["level"] > D.ACCEPT]}}
    return CHECK.golden(task)


def script(task):
    finds = [{"tool": "find_controls", "args": {"topics": ["access", "backup"]}}] if task["kind"] == "risk_treatment" else []
    return [{"tool": "search_documents", "args": {"folder": P.OPEN, "query": "company profile"}}, {"tool": "read_document", "args": {"path": P.PROFILE_PATH}}] + \
           [{"tool": "read_document", "args": {"path": f"{P.OPEN}/{f}"}} for f in CHECK.REFERENCE[task["kind"]]] + finds + [golden(task)]

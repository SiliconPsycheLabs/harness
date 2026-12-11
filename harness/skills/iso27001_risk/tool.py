"""The ISMS risk tools that take the counting and the long lists: the Statement of Applicability (93 controls) and the internal audit
programme (every clause and every applicable control). The model chooses and justifies (which controls are excluded and why, which are
implemented, who audits which area and when); the program writes the rows, the same way every time."""
import datetime
import re

from harness import msheets
from harness.companies import isms
from harness.companies import isms_data as D
from harness.companies.annex_a import ANNEX_A

P = isms.profile()      # the test company, or the company the orchestrator runs for (companies/isms.py)

HEADS = {"en": {"soa": ["Control", "Title", "Applicable", "Justification", "Implemented"], "programme": ["Area", "Clause or control", "Auditor", "Date"]},
         "it": {"soa": ["Controllo", "Titolo", "Applicabile", "Giustificazione", "Implementato"], "programme": ["Area", "Punto o controllo", "Auditor", "Data"]}}
SHEET = {"en": {"soa": "SoA", "programme": "Programme"}, "it": {"soa": "SoA", "programme": "Programma"}}
SELECTED = {"en": "Selected by the risk assessment", "it": "Selezionato dalla valutazione del rischio"}
STOP = {"the", "and", "for", "with", "of", "to", "in", "on", "or", "by", "from", "into"}
CLAUSE_WORD = {"en": "Clause", "it": "Punto"}

# Where each clause and each Annex A control is audited: clauses by the area that runs them, controls by chapter and subject.
CLAUSES = getattr(P, "AUDIT_CLAUSES", None) or {"Information security management": [4, 6, 9, 10], "Top management": [5], "Human resources": [7], "IT operations": [8]}
CONTROL_AREA = [(range(1, 5), "Top management"), (range(19, 24), "Purchasing and suppliers"), ((31, 34), "Data protection and compliance"),
                ((32, 33), "Finance and accounting")]


def area_of(control):
    if hasattr(P, "area_of"):           # a company with audit areas of its own maps the controls to them
        return P.area_of(control)
    chapter, n = (int(x) for x in control.split("."))
    if chapter == 6:
        return "Human resources"
    if chapter == 7:
        return "Operations and production"
    if chapter == 8:
        return "IT operations"
    for rule, area in CONTROL_AREA:
        if n in rule:
            return area
    return "Information security management"


def write_soa(root, path, exclusions, implemented, sheet=None, language="en"):
    return msheets.soa(root, path, exclusions, implemented, sheet, language, controls=ANNEX_A, heads={k: v["soa"] for k, v in HEADS.items()},
                       sheets={k: v["soa"] for k, v in SHEET.items()}, selected=SELECTED,
                       unknown="{c!r} is not a control of Annex A 2022 (the IDs run from 5.1 to 8.34): name an ID of the reference file",
                       unknown_implemented="{c!r} in implemented is not a control of Annex A 2022: name an ID of the reference file")


def write_audit_programme(root, path, assignments, sheet=None, language="en"):
    def items(name, lang):
        return [f"{CLAUSE_WORD[lang]} {c}" for c in CLAUSES.get(name, [])] + ["A." + c for c in D.APPLICABLE if area_of(c) == name]
    return msheets.programme(root, path, assignments, sheet, language, owners=D.OWNER_OF_AREA, items_of=items, heads={k: v["programme"] for k, v in HEADS.items()},
                             sheets={k: v["programme"] for k, v in SHEET.items()})


def _stem(w):
    return w[:5]


def _matches(topic):
    words = [_stem(w) for w in re.findall(r"[a-z]+", str(topic).casefold()) if len(w) >= 3 and w not in STOP]
    if not words:
        raise ValueError(f"{topic!r} holds no usable word: give one or two words of the subject, for example backup or access")
    hits = []
    for n, (cid, title) in enumerate(ANNEX_A):
        tw = {_stem(x) for x in re.findall(r"[a-z]+", title.casefold())}
        score = sum(1 for w in words if w in tw)
        if score:
            hits.append((-score, n, cid, title))
    hits.sort()
    return [{"id": c, "title": ti} for _, _, c, ti in hits[:12]]


def find_controls(root, topic=None, topics=None):
    """The Annex A 2022 controls whose title holds the words of each topic (a word matches a title word that starts the same five letters),
    best match first, in Annex order within the same score. `topics` is a list: one call for the whole register, the answer grouped per topic.
    `topic` (one string) is still accepted and answers the same way."""
    import json
    asked = ([topic] if topic is not None else []) + list(topics or [])
    if not asked:
        raise ValueError("give the topics of the register in `topics`, one or two words each, for example [\"access\", \"backup\", \"malware\"]")
    asked = list(dict.fromkeys(str(t).strip() for t in asked))
    out = []
    for t in asked:
        found = _matches(t)
        out.append({"topic": t, "controls": found} if found else {"topic": t, "controls": [], "note": f"no title of Annex A 2022 holds {t!r}: try another word (for example network, supplier, malware, backup, access)"})
    return json.dumps(out, ensure_ascii=False)


TREAT_HEADS = {"en": ["Risk", "Level", "Option", "Controls", "Owner", "Due date"], "it": ["Rischio", "Livello", "Opzione", "Controlli", "Responsabile", "Scadenza"]}
TREAT_SHEET = {"en": "Treatment", "it": "Trattamento"}
REGISTER_FILE = "risk_register_fixed.txt"


def _register(root):
    """The fixed register the request names, read from its file: [(id, asset, threat, level)], in file order."""
    from harness.skills.excel.tool import real
    with open(real(root, f"{P.OPEN}/{REGISTER_FILE}"), encoding="utf-8") as f:
        rows = [[c.strip() for c in line.split("|")] for line in f]
    return [(r[0], r[1], r[2], int(r[5])) for r in rows if len(r) == 7 and re.fullmatch(r"R\d+", r[0]) and r[5].isdigit()]


def write_treatment(root, path, treatments, sheet=None, language="en"):
    """The risk treatment plan: one row for every risk of the fixed register above the acceptance level of the method, with the level
    of the register, written by the program; the model gives, per risk, the option, the controls, the owner and the due date. A risk at or
    below the acceptance level, a risk not in the register, a missing risk, an unknown option or control ID, or a date outside 2027 is
    refused with the list of what to change."""
    lang = msheets.lang_of(language, TREAT_HEADS)
    reg = _register(root)
    level = {rid: lv for rid, _, _, lv in reg}
    to_treat = [(rid, a, t, lv) for rid, a, t, lv in reg if lv > D.ACCEPT]
    given, errors = {}, []
    for t in treatments or []:
        m = re.search(r"R\d+", str(t.get("risk", "")).upper())
        rid = m.group(0) if m else str(t.get("risk"))
        if rid not in level:
            errors.append(f"{t.get('risk')!r} is not a risk of the register")
        elif level[rid] <= D.ACCEPT:
            errors.append(f"{rid} has level {level[rid]}, at or below the acceptance level {D.ACCEPT}: it is not treated, leave it out")
        elif rid in given:
            errors.append(f"{rid} is given twice: give one treatment per risk")
        else:
            given[rid] = t
    missing = [f"{rid} ({a}, {th}, level {lv})" for rid, a, th, lv in to_treat if rid not in given]
    if missing:
        errors.append("these risks are above the acceptance level and need a treatment: " + "; ".join(missing))
    rows = []
    for rid, _, _, lv in to_treat:
        t = given.get(rid)
        if t is None:
            continue
        opt = str(t.get("option", "")).strip().casefold()
        if opt not in D.OPTIONS:
            errors.append(f"{rid}: option {t.get('option')!r} is not one of {', '.join(D.OPTIONS)}")
        ids = list(dict.fromkeys(re.findall(r"\d\.\d{1,2}", " ".join(str(c) for c in t.get("controls") or []))))
        bad = [i for i in ids if i not in {c for c, _ in ANNEX_A}]
        if bad:
            errors.append(f"{rid}: {bad} are not controls of Annex A 2022: use IDs find_controls returned")
        if not ids and opt != "retain":
            errors.append(f"{rid}: no control: give the IDs find_controls returned")
        if not any(str(t.get("owner", "")).strip().casefold() == n.casefold() for n in P.PEOPLE):
            errors.append(f"{rid}: owner {t.get('owner')!r} is not a person of the organisation chart")
        try:
            due = msheets.date_text(t.get("due_date", ""))
            if not D.in_window(datetime.date.fromisoformat(due)):
                errors.append(f"{rid}: due date {due} is not {D.window_said('en')}")
        except ValueError as e:
            errors.append(f"{rid}: {e}")
            due = ""
        rows.append([rid, str(lv), opt, ", ".join(ids), str(t.get("owner", "")).strip(), due])
    if errors:
        raise ValueError("; ".join(errors))
    return msheets.write_sheet(root, path, sheet or TREAT_SHEET[lang], TREAT_HEADS[lang], rows)

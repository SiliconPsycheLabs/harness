"""The ISO 9001 tools that take the counting and the long lists: the learners' satisfaction indicators (the number of answers and the
mean of each question per course, computed by the program) and the internal audit programme (every clause 4 to 10 and every process).
The model chooses and justifies (who audits which process and when, which courses are flagged against the profile's threshold); the
program counts and writes the rows, the same way every time."""
import csv
import io
import json
import os
from decimal import ROUND_HALF_UP, Decimal

from harness import msheets
from harness.companies import aula_data as D
from harness.companies import aula_training as P

HEADS = {"en": ["Process", "Clauses", "Auditor", "Date"], "it": ["Processo", "Punti", "Auditor", "Data"]}
SHEET = {"en": "Programme", "it": "Programma"}
CLAUSE_WORD = {"en": "Clause", "it": "Punto"}


def _real(root, path):
    return os.path.join(str(root), os.path.normpath("/" + str(path).lstrip("/")).lstrip("/"))


def satisfaction_indicators(root, path):
    full = _real(root, path)
    if not os.path.isfile(full):
        raise ValueError(f"no survey answers at {path}")
    os.makedirs(os.path.join(str(root), "_log"), exist_ok=True)
    with open(os.path.join(str(root), "_log", "reads.txt"), "a") as f:
        f.write(os.path.normpath("/" + str(path).lstrip("/")) + "\n")
    reader = csv.DictReader(io.StringIO(open(full, encoding="utf-8").read()))
    questions = [c for c in (reader.fieldnames or []) if c != "course"]
    if "course" not in (reader.fieldnames or []) or not questions:
        raise ValueError("the file is not a survey: it needs a column course and one column for each question")
    courses = {}
    for row in reader:
        c = courses.setdefault(row["course"], {"answers": 0, "scores": {q: [] for q in questions}})
        c["answers"] += 1
        for q in questions:
            v = (row.get(q) or "").strip()
            if v:
                if not v.isdigit() or not 1 <= int(v) <= 5:
                    raise ValueError(f"{row['course']}: {v!r} is not a score from 1 to 5")
                c["scores"][q].append(int(v))
    out = []
    for name, c in courses.items():
        means = {q: str((Decimal(sum(s)) / Decimal(len(s))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if s else "no answers" for q, s in c["scores"].items()}
        out.append({"course": name, "answers": c["answers"], "means": means})
    return json.dumps({"note": "answers is the number of learners who returned the survey; each mean is over the answers given to that question, rounded to two decimals",
                       "courses": out}, ensure_ascii=False)


def write_audit_programme(root, path, assignments, sheet=None, language="en"):
    def items(name, lang):
        return [f"{CLAUSE_WORD[lang]} {c}" for c in D.CLAUSES.get(name, [])]
    return msheets.programme(root, path, assignments, sheet, language, owners=D.OWNER_OF_AREA, items_of=items, heads={k: v for k, v in HEADS.items()},
                             sheets=SHEET, independent=True)

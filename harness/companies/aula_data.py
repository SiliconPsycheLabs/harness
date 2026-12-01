"""The fixed inputs of the ISO 9001 skill (`iso9001_ms`), written into the quality management system folder by the skill's `prepare`.
Everything is deterministic: the same seed gives the same file. The survey answers are seeded; the check recomputes the indicators
from the same seed, apart from the tool."""
import os
import random
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

from harness.companies import aula_training as P

OPEN = P.OPEN
QUESTIONS = ["clarity", "trainer", "usefulness", "organisation"]
SURVEY = "survey_answers.csv"
THRESHOLD = Fraction(P.THRESHOLD)
OWNER_OF_AREA = dict(P.AUDIT_AREAS)
OWNER_OF_PROCESS = {p: o for p, o, _ in P.PROCESSES}
# Clause 4 to 10 of ISO 9001:2015 by the process that runs it (no Annex A in this standard).
CLAUSES = {"Marketing and enrolment": [4], "Course design": [8], "Course delivery": [8], "Learner assessment and certification": [8], "Trainer selection and evaluation": [7],
           "Purchasing and external providers": [8], "Customer feedback and complaints": [9, 10], "Administration and invoicing": [5, 6]}
STAGES = {"en": ["Inputs", "Plan", "Review", "Verification", "Validation"], "it": ["Input", "Pianificazione", "Riesame", "Verifica", "Validazione"]}


def survey_rows(seed):
    """(rows, flagged courses): the answers per learner of each course, with a few skipped questions (None). Means never fall within 0.06 of the threshold."""
    for k in range(10000):
        r = random.Random(f"survey:{seed}:{k}")
        rows = []
        for course in P.COURSE_TITLES:
            bias = r.choice([0.0, 0.0, 0.5, -0.5, -0.9])
            for n in range(r.randint(9, 14)):
                ans = []
                for _ in QUESTIONS:
                    v = None if r.random() < 0.04 else min(5, max(1, round(r.gauss(4.3 + bias, 0.8))))
                    ans.append(v)
                rows.append((course, f"L{len(rows) + 1:03d}", *ans))
        ind = indicators(rows)
        means = [m for c in ind.values() for m in c["means"]]
        flagged = [c for c, v in ind.items() if any(m < THRESHOLD for m in v["means"])]
        if all(abs(m - THRESHOLD) > Fraction(6, 100) for m in means) and 1 <= len(flagged) <= 3:
            return rows, flagged
    raise RuntimeError("no survey")


def indicators(rows):
    """Per course: the number of learners and the exact mean of each question over the answers given."""
    out = {}
    for course, _, *ans in rows:
        c = out.setdefault(course, {"answers": 0, "scores": [[] for _ in QUESTIONS]})
        c["answers"] += 1
        for q, v in enumerate(ans):
            if v is not None:
                c["scores"][q].append(v)
    return {c: {"answers": v["answers"], "means": [Fraction(sum(s), len(s)) for s in v["scores"]]} for c, v in out.items()}


def two_places(x):
    return str((Decimal(x.numerator) / Decimal(x.denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def survey_csv(seed):
    rows, _ = survey_rows(seed)
    return "\n".join(["course," + ",".join(QUESTIONS)] + [",".join([c] + ["" if v is None else str(v) for v in ans]) for c, _, *ans in rows]) + "\n"


def write(root, name, text):
    full = os.path.join(str(root), OPEN.lstrip("/"), name)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)

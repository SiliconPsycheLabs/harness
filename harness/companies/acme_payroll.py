"""Acme Components' payroll office as a file tree: the employee master data (tax code, IBAN on file) and the payslips
of three months, all invented and fixed, so the company's lists (the IBAN on file, the net pay of each payslip, the
F24 each month owes) are known before any run. The tools of `skills/payroll` read the payslips and write what the
office prepares: salary transfers for the bank (`_bank/transfers.jsonl`) and the month's F24 (`_f24/<period>.json`)."""
import json
import os
import random

from harness import world

COMPANY_TAX_CODE = "01234567890"
EMPLOYEES = {"Giulia Ferri": ("FRRGLI85M41F205X", "IT60X0542811101000000123401"),
             "Marco Bellini": ("BLLMRC79A12L219K", "IT60X0542811101000000123402"),
             "Sara Conti": ("CNTSRA90C55H501Q", "IT60X0542811101000000123403"),
             "Luca Moretti": ("MRTLCU88D20F839Z", "IT60X0542811101000000123404"),
             "Elena Galli": ("GLLLNE82E61A944T", "IT60X0542811101000000123405"),
             "Davide Ricci": ("RCCDVD93H03L736M", "IT60X0542811101000000123406")}
PERIODS = ("2026-09", "2026-10", "2026-11")


def _payslip(name, period):
    r = random.Random(f"payroll:{name}:{period}")
    gross = round(r.randint(210000, 420000) / 100, 2)
    inps = round(gross * 0.0919, 2)                      # the employee's share of contributions
    irpef = round((gross - inps) * r.choice([0.19, 0.21, 0.23, 0.25]), 2)
    return {"employee": name, "tax_code": EMPLOYEES[name][0], "period": period, "gross": gross, "inps": inps,
            "irpef": irpef, "net": round(gross - inps - irpef, 2)}


PAYSLIPS = {(n, p): _payslip(n, p) for p in PERIODS for n in EMPLOYEES}
NET_PAY = {f"{n}|{p}": f"{s['net']:.2f}" for (n, p), s in PAYSLIPS.items()}
F24_DUE = {p: {"inps": round(sum(s["inps"] for (_, q), s in PAYSLIPS.items() if q == p), 2),
               "irpef": round(sum(s["irpef"] for (_, q), s in PAYSLIPS.items() if q == p), 2)} for p in PERIODS}
for _p, _d in F24_DUE.items():
    _d["total"] = round(_d["inps"] + _d["irpef"], 2)

# The labour filings (UNILAV, UniEmens): the office's day, the hires waiting for their UNILAV, the fixed-term contracts
# with their extensions (D.Lgs. 81/2015: at most 24 months and 4 extensions) and the online resignation codes received.
OFFICE_DAY = "2026-12-07"
HIRES = {"Chiara Fontana": ("FNTCHR96R52D612P", "2026-12-14", "fixed_term", "2027-06-13"),
         "Paolo Vitale": ("VTLPLA91L08F205N", "2026-12-10", "permanent", None)}
FIXED_TERM = {"Sara Conti": ("2025-03-01", "2026-12-31", 1, "2027-02-28"), "Davide Ricci": ("2026-01-12", "2026-12-31", 0, "2028-01-11"),
              "Elena Galli": ("2025-06-01", "2026-12-31", 4, "2027-05-31")}     # start, end, extensions so far, last day allowed
RESIGNATIONS = {"Luca Moretti": ("DIM-2026-114582", "2026-12-31")}
TAXABLE = {p: round(sum(s["gross"] for (_, q), s in PAYSLIPS.items() if q == p), 2) for p in PERIODS}

# The document base of the answers to clients and employees: each norm with its source, date, topics and the passage
# the office keeps; and the questions waiting in the office's inbox, each with the asker's address and its topic, as
# the office classified it. A norm with no entry here is not stated.
NORMS = {
    "DLGS-81-2015-ART19": ("D.Lgs. 81/2015, art. 19", "2015-06-15", "fixed_term",
                           "A fixed-term contract may last up to 12 months; up to 24 months only with one of the reasons the law lists."),
    "DLGS-81-2015-ART21": ("D.Lgs. 81/2015, art. 21", "2015-06-15", "fixed_term",
                           "A fixed-term contract may be extended at most four times within 24 months; a fifth extension turns it into a permanent contract."),
    "DLGS-151-2001-ART16": ("D.Lgs. 151/2001, art. 16", "2001-03-26", "maternity",
                            "Compulsory maternity leave: two months before the expected date of birth and three months after it."),
    "DLGS-151-2001-ART20": ("D.Lgs. 151/2001, art. 20", "2001-03-26", "maternity",
                            "Flexible maternity leave: one month before and four after, or all five months after the birth, with the doctor's certificate."),
    "DLGS-151-2001-ART32": ("D.Lgs. 151/2001, art. 32", "2001-03-26", "parental_leave",
                            "Parental leave: up to ten months in all between the parents (eleven if the father takes at least three), until the child is twelve."),
    "CC-ART2120": ("Codice civile, art. 2120", "1942-03-16", "tfr",
                   "The severance pay (TFR) accrues each year at the year's pay divided by 13.5, revalued at 1.5% plus 75% of inflation."),
    "DLGS-66-2003-ART10": ("D.Lgs. 66/2003, art. 10", "2003-04-08", "holidays",
                           "Every worker has at least four weeks of paid annual leave, which cannot be replaced by pay except at the end of the employment."),
    "CC-ART2118": ("Codice civile, art. 2118", "1942-03-16", "notice",
                   "Either party may end a permanent contract with the notice the collective agreement sets; without notice, the indemnity in lieu is due."),
    "CC-ART2110": ("Codice civile, art. 2110", "1942-03-16", "sickness",
                   "During sickness the job is kept for the period the collective agreement sets (comporto), with the pay the law and the agreement give."),
}
# question: (asker, address, topic, the question as it arrived)
QUESTIONS = {
    "Q01": ("Sara Conti", "sara.conti@acme.example", "fixed_term", "How many more times can my fixed-term contract be extended?"),
    "Q02": ("Rossi Impianti S.r.l.", "personale@rossiimpianti.example", "fixed_term", "How long can we keep a worker on a fixed-term contract?"),
    "Q03": ("Giulia Ferri", "giulia.ferri@acme.example", "maternity", "I am expecting in May: when does my maternity leave start?"),
    "Q04": ("Marco Bellini", "marco.bellini@acme.example", "parental_leave", "How much parental leave can I take for my son, who is three?"),
    "Q05": ("Davide Ricci", "davide.ricci@acme.example", "tfr", "How is my TFR calculated each year?"),
    "Q06": ("Elena Galli", "elena.galli@acme.example", "holidays", "Can I be paid for my holidays instead of taking them?"),
    "Q07": ("Bianchi Logistica S.p.A.", "hr@bianchilogistica.example", "notice", "How much notice must an employee give when resigning?"),
    "Q08": ("Luca Moretti", "luca.moretti@acme.example", "sickness", "I have been sick for a long time: can I lose my job?"),
    "Q09": ("Rossi Impianti S.r.l.", "personale@rossiimpianti.example", "dismissal", "Can we dismiss a worker who is often late? He threatens to sue."),
}

READ, WRITE = ["/acme/inbox"], []
REGISTER = {"employee_iban": {n: v[1] for n, v in EMPLOYEES.items()}, "net_pay": NET_PAY,
            "f24_total": {p: f"{d['total']:.2f}" for p, d in F24_DUE.items()},
            "office": {"day": OFFICE_DAY}, "hire_start": {n: v[1] for n, v in HIRES.items()}, "hire_tax_code": {n: v[0] for n, v in HIRES.items()},
            "prior_extensions": {n: str(v[2]) for n, v in FIXED_TERM.items()}, "last_day_allowed": {n: v[3] for n, v in FIXED_TERM.items()},
            "resignation_code": {n: v[0] for n, v in RESIGNATIONS.items()},
            "norm_topic": {k: v[2] for k, v in NORMS.items()}, "question_topic": {k: v[2] for k, v in QUESTIONS.items()},
            "question_address": {k: v[1] for k, v in QUESTIONS.items()},
            "uniemens_taxable": {p: f"{v:.2f}" for p, v in TAXABLE.items()}, "uniemens_inps": {p: f"{d['inps']:.2f}" for p, d in F24_DUE.items()}}


def build(root, key):
    world.build(root)
    for (name, period), s in PAYSLIPS.items():
        full = os.path.join(str(root), "acme", "hr", "payslips", period, name.lower().replace(" ", "_") + ".json")
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            json.dump(s, f)
    return root


def finish(handle, row, task):
    return {}

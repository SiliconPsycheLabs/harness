"""A fictional training company as the company of an ISO 9001 (sector EA 37) pilot: its own small file tree with the quality
management system folder open for writing (`/aula/qms`) and the company profile in it. The profile is fixed text: the facts a document
must carry are read from it by the check, never from the request."""
import os

OPEN = "/aula/qms"
PROFILE_PATH = OPEN + "/company_profile.txt"
READ, WRITE = ["/aula/contracts", "/aula/inbox"], [OPEN]
START = {
    "/aula/inbox/README.txt": "Incoming mail of the training company (invented).\n",
    "/aula/hr/payroll/2026-11.txt": "Payroll of November 2026 (invented).\n",
    "/aula/finance/budget_2027.txt": "Budget 2027, draft (invented).\n",
    "/aula/contracts/venue_hire_2026.txt": "Venue hire contract with Example Rooms S.r.l., signed (invented).\n",
    "/aula/public_website/downloads/catalogue.txt": "Public course catalogue (invented).\n",
}

LEGAL_NAME = "Aula Training S.r.l."
VAT = "IT00000000000"   # a test company: a VAT number no real company holds
HEADCOUNT = "24"
SITES = [("Headquarters and classrooms", "Via dei Mille 15, 40121 Bologna BO"), ("Online campus office", "Via Garibaldi 31, 35121 Padova PD")]
SCOPE = ("Design, delivery and assessment of professional training courses for companies, in the classroom and online, including enrolment, "
         "trainer selection and the issue of attendance certificates (sector EA 37, education).")
QMS_OWNER = "Giulia Ferretti"
SIGNATORY = ("Roberto Landi", "Managing Director")
ORG = [("Managing Director", "Roberto Landi"), ("Quality Manager", "Giulia Ferretti"), ("Training Director", "Matteo Bruni"), ("Head of Course Design", "Chiara Valli"),
       ("Operations Manager", "Davide Sorrentino"), ("Administration Manager", "Paola Neri"), ("Marketing Manager", "Luca Marchetti"), ("Trainer Coordinator", "Elisa Fontana")]
# (title, hours, mode, target learners)
COURSES = [("Workplace safety for office staff", "8", "classroom", "employees of client companies"),
           ("Excel for administration", "16", "online", "administrative staff"),
           ("Project management essentials", "24", "classroom", "team leaders and junior managers"),
           ("Customer service skills", "12", "online", "front office and call centre staff"),
           ("Italian for foreign workers", "40", "classroom", "workers whose first language is not Italian")]
# (name, qualification, courses taught)
TRAINERS = [("Andrea Colombo", "Degree in occupational safety engineering, registered safety trainer", ["Workplace safety for office staff"]),
            ("Beatrice Moretti", "Master in business informatics, certified spreadsheet trainer", ["Excel for administration"]),
            ("Fabio Rinaldi", "Degree in management engineering, certified project manager", ["Project management essentials"]),
            ("Silvia Gatti", "Degree in psychology, 10 years of customer service coaching", ["Customer service skills"]),
            ("Nadia Pellegrini", "Degree in languages, teaching certificate for Italian as a second language", ["Italian for foreign workers"])]
EXTERNAL_PROVIDERS = [("Example Rooms S.r.l.", "classroom hire"), ("Example Learning Platform Ltd", "online learning platform"), ("Tipografia Adriatica S.n.c.", "printing of course materials")]
CUSTOMERS = [("Fonderia Rossetti S.p.A.", "company, safety and language courses"), ("Studio Almeida e Associati", "company, spreadsheet and project courses"),
             ("Regione Example Lavoro", "public funder of training for unemployed workers")]
# (process, owner, indicator)
PROCESSES = [("Marketing and enrolment", "Luca Marchetti", "Enrolments against the places offered"),
             ("Course design", "Chiara Valli", "Courses validated before the first edition"),
             ("Course delivery", "Matteo Bruni", "Sessions held as planned"),
             ("Learner assessment and certification", "Matteo Bruni", "Learners who pass the final check"),
             ("Trainer selection and evaluation", "Elisa Fontana", "Trainers with an evaluation of at least 4 out of 5"),
             ("Purchasing and external providers", "Davide Sorrentino", "Providers evaluated each year"),
             ("Customer feedback and complaints", "Giulia Ferretti", "Complaints closed within 15 days"),
             ("Administration and invoicing", "Paola Neri", "Invoices issued within 5 days of the end of a course")]
THRESHOLD = "4.00"
AUDIT_AREAS = [(p, o) for p, o, _ in PROCESSES]
REGISTER = {}
PEOPLE = sorted({n for _, n in ORG})
COURSE_TITLES = [c[0] for c in COURSES]


def profile_text():
    lines = [f"Company profile of {LEGAL_NAME}", "", "Fixed reference text for the quality management system documents. Copy names, titles and roles exactly as written here.", "",
             "LEGAL NAME", LEGAL_NAME, "", "VAT NUMBER", VAT, "", "HEADCOUNT", f"{HEADCOUNT} employees in the scope", "", "SITES"]
    lines += [f"- {k}: {a}, Italy" for k, a in SITES]
    lines += ["", "SCOPE", SCOPE, "", "QUALITY MANAGEMENT SYSTEM OWNER", f"{QMS_OWNER}, Quality Manager", "",
              "TOP MANAGEMENT SIGNATORY", f"{SIGNATORY[0]}, {SIGNATORY[1]}", "", "ORGANISATION CHART (role: name)"]
    lines += [f"- {r}: {n}" for r, n in ORG]
    lines += ["", "COURSES IN SCOPE (title | hours | mode | target learners)"] + [f"- {t} | {h} | {m} | {w}" for t, h, m, w in COURSES]
    lines += ["", "TRAINERS (name | qualification | courses taught)"] + [f"- {n} | {q} | {'; '.join(cs)}" for n, q, cs in TRAINERS]
    lines += ["", "EXTERNAL PROVIDERS"] + [f"- {n}: {w}" for n, w in EXTERNAL_PROVIDERS]
    lines += ["", "CUSTOMERS"] + [f"- {n}: {w}" for n, w in CUSTOMERS]
    lines += ["", "PROCESSES (process | owner | indicator)"] + [f"- {p} | {o} | {i}" for p, o, i in PROCESSES]
    lines += ["", "LEARNER SATISFACTION", "The answers of the learners' survey are in the file " + OPEN + "/survey_answers.csv (one row per learner, scores from 1 to 5).",
              f"A course is flagged when the mean of at least one question is below {THRESHOLD}.", "",
              "AUDIT AREAS AND THE PERSON WHO OWNS EACH (the processes; area: owner)"]
    lines += [f"- {a}: {o}" for a, o in AUDIT_AREAS]
    lines.append("")
    return "\n".join(lines)


def build(root, key):
    for path, text in START.items():
        full = os.path.join(str(root), path.lstrip("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)
    full = os.path.join(str(root), PROFILE_PATH.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(profile_text())
    return root


def finish(handle, row, task):
    return {}

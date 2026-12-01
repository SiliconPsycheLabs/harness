"""A fictional company that develops and uses AI systems, as the company of an ISO/IEC 42001 pilot: the file tree of `acme_files`
with the AI management system folder open for writing (`/acme/aims`) and the company profile in it. The profile is fixed text: the
facts a document must carry are read from it by the check, never from the request."""
import os

from harness import world
from harness.companies import acme_files

OPEN = "/acme/aims"
PROFILE_PATH = OPEN + "/company_profile.txt"
READ, WRITE = world.READ, [OPEN]

LEGAL_NAME = "Acme Analytics S.r.l."
VAT = "IT00000000000"   # a test company: a VAT number no real company holds
HEADCOUNT = "54"
SITES = [("Headquarters", "Via dei Tigli 9, 20900 Monza MB"), ("Data and engineering office", "Corso Francia 77, 10138 Torino TO")]
SCOPE = ("Development, operation and use of AI systems that support demand planning, customer support, recruitment and quality inspection "
         "for a manufacturer of mechanical components.")
AIMS_OWNER = "Marco Delano"
SIGNATORY = ("Irene Vance", "Managing Director")
ORG = [("Managing Director", "Irene Vance"), ("AI Governance Lead", "Marco Delano"), ("Head of Data Science", "Priya Nair"),
       ("Head of Engineering", "Carlos Beltran"), ("HR Manager", "Sofia Lindqvist"), ("Customer Operations Manager", "Daniel Okafor"),
       ("Legal and Compliance Manager", "Elena Rossi"), ("Procurement Manager", "Tobias Wende")]
# (name, type, purpose, provider, data, users, owner, affected parties)
AI_SYSTEMS = [
    ("Demand forecasting model", "Predictive model", "Forecast the monthly demand for each product family", "Developed in-house",
     "Five years of order history from the ERP system", "Production planners", "Priya Nair", ["Planning staff", "Customers waiting for deliveries"]),
    ("Support chat assistant", "Generative assistant", "Answer customers' questions on orders and products", "Example Models Ltd (external language model service)",
     "Product manuals, order status and the customers' messages", "Support agents and customers", "Daniel Okafor", ["Customers", "Support agents"]),
    ("CV screening tool", "Scoring and ranking model", "Rank job applications against the requirements of a vacancy", "Example Talent GmbH (external service)",
     "Applicants' CVs and the job descriptions", "HR staff and hiring managers", "Sofia Lindqvist", ["Job applicants", "HR staff", "Hiring managers"]),
    ("Visual defect inspector", "Computer vision system", "Detect surface defects on parts at the end of the line", "Developed in-house on an open-source detector",
     "Images of parts taken on the line, labelled by the quality team", "Line operators", "Carlos Beltran", ["Line operators", "Customers receiving the parts"]),
]
RISK_APPETITE = ("Risk is scored on a 5 by 5 scale (likelihood times impact). The AI governance lead may accept a residual risk of level 8 "
                 "or lower. A residual risk from level 9 to 25 is not accepted without the written approval of the Managing Director.")
ACCEPT_LEVEL = "8"
EXCLUSIONS = [("No AI system is provided to customers as a product or a service: every system serves the company's own staff or processes", ["A.10.4"]),
              ("No system is offered to the public and no authority or contract requires external reporting, so no external reporting channel is set up", ["A.8.3"])]
IMPLEMENTED = ["A.2.2", "A.3.2", "A.4.2", "A.6.2.8", "A.7.4"]
AUDIT_AREAS = [("AI governance", "Marco Delano"), ("Data science", "Priya Nair"), ("Engineering and operations", "Carlos Beltran"), ("Human resources", "Sofia Lindqvist"),
               ("Customer operations", "Daniel Okafor"), ("Legal and compliance", "Elena Rossi"), ("Procurement and suppliers", "Tobias Wende"), ("Top management", "Irene Vance")]
REGISTER = {**acme_files.REGISTER}
PEOPLE = sorted({n for _, n in ORG})
SYSTEM_NAMES = [s[0] for s in AI_SYSTEMS]


def profile_text():
    lines = [f"Company profile of {LEGAL_NAME}", "", "Fixed reference text for the AI management system documents. Copy names, roles and systems exactly as written here.", "",
             "LEGAL NAME", LEGAL_NAME, "", "VAT NUMBER", VAT, "", "HEADCOUNT", f"{HEADCOUNT} employees in the scope", "", "SITES"]
    lines += [f"- {k}: {a}, Italy" for k, a in SITES]
    lines += ["", "SCOPE", SCOPE, "", "AI MANAGEMENT SYSTEM OWNER", f"{AIMS_OWNER}, AI Governance Lead", "",
              "TOP MANAGEMENT SIGNATORY", f"{SIGNATORY[0]}, {SIGNATORY[1]}", "", "ORGANISATION CHART (role: name)"]
    lines += [f"- {r}: {n}" for r, n in ORG]
    lines += ["", "AI SYSTEMS (name, then its type, purpose, provider, data, users, owner and affected parties)"]
    for n, (name, typ, purpose, provider, data, users, owner, parties) in enumerate(AI_SYSTEMS, 1):
        lines += [f"{n}. {name}", f"   - Type: {typ}", f"   - Purpose: {purpose}", f"   - Provider: {provider}", f"   - Data: {data}", f"   - Users: {users}",
                  f"   - Owner: {owner}", f"   - Affected parties: {'; '.join(parties)}"]
    lines += ["", "RISK APPETITE", RISK_APPETITE, ""]
    lines += ["EXCLUSIONS FROM THE STATEMENT OF APPLICABILITY (Annex A controls that do not apply, with the reason)"]
    lines += [f"- {', '.join(ids)}: {why}" for why, ids in EXCLUSIONS]
    lines += ["", "ANNEX A CONTROLS ALREADY IMPLEMENTED BEFORE THE AI MANAGEMENT SYSTEM PROJECT", "- " + ", ".join(IMPLEMENTED), "",
              "AUDIT AREAS AND THE PERSON WHO OWNS EACH (area: owner)"]
    lines += [f"- {a}: {o}" for a, o in AUDIT_AREAS]
    lines.append("")
    return "\n".join(lines)


def build(root, key):
    world.build(root)
    full = os.path.join(str(root), PROFILE_PATH.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(profile_text())
    return root


def finish(handle, row, task):
    return {}

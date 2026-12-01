"""The AI profile of Acme Components (`acme_isms`), for its ISO/IEC 42001 goal: the same company, people and sites as the
ISO/IEC 27001 pilot, plus the AI systems it develops and uses, written to its own folder (`/acme/isms/aims`) so the 27001 skills
see nothing new. The 42001 skills bound to `acme_isms` (`iso42001_isms`, `iso42001_docs`) read their facts from here and
write the profile in their `prepare`. Fixed text, no randomness."""
import os

from harness.companies import acme_isms as C

OPEN = C.OPEN + "/aims"
PROFILE_PATH = OPEN + "/company_profile.txt"
READ, WRITE = C.READ, C.WRITE
REGISTER = C.REGISTER

LEGAL_NAME, VAT, HEADCOUNT, SITES, SIGNATORY, ORG = C.LEGAL_NAME, C.VAT, C.HEADCOUNT, C.SITES, C.SIGNATORY, C.ORG
SCOPE = ("Development, operation and use of the AI systems that support demand planning, customer support, recruitment and quality "
         "inspection in the design, manufacture and distribution of precision mechanical components.")
AIMS_OWNER = C.ISMS_OWNER
RISK_APPETITE = C.RISK_APPETITE.replace("The ISMS owner", "The AI management system owner")
ACCEPT_LEVEL = C.ACCEPT_LEVEL
# (name, type, purpose, provider, data, users, owner, affected parties)
AI_SYSTEMS = [
    ("Demand forecasting model", "Predictive model", "Forecast the monthly demand for each product family", "Developed in-house",
     "Five years of order history from the ERP system", "Production planners", "Owen Blake", ["Planning staff", "Customers waiting for deliveries"]),
    ("Support chat assistant", "Generative assistant", "Answer customers' questions on orders and products", "Example Models Ltd (external language model service)",
     "Product manuals, order status and the customers' messages", "Sales office staff and customers", "Paolo Ferri", ["Customers", "Sales office staff"]),
    ("CV screening tool", "Scoring and ranking model", "Rank job applications against the requirements of a vacancy", "Example Talent GmbH (external service)",
     "Applicants' CVs and the job descriptions", "HR staff and hiring managers", "Helen Marsh", ["Job applicants", "HR staff", "Hiring managers"]),
    ("Visual defect inspector", "Computer vision system", "Detect surface defects on parts at the end of the line", "Developed in-house on an open-source detector",
     "Images of parts taken on the line, labelled by the quality team", "Line operators", "Owen Blake", ["Line operators", "Customers receiving the parts"]),
]
AI_SUPPLIERS = [("Example Models Ltd", "external language model service", "Support chat assistant"),
                ("Example Talent GmbH", "external CV screening service", "CV screening tool")]
EXCLUSIONS = [("No AI system is provided to customers as a product or a service: every system serves the company's own staff or processes", ["A.10.4"]),
              ("No system is offered to the public and no authority or contract requires external reporting, so no external reporting channel is set up", ["A.8.3"])]
IMPLEMENTED = ["A.2.2", "A.3.2", "A.4.2", "A.6.2.8", "A.7.4"]
AUDIT_AREAS = [("AI governance", "Lucia Marin"), ("IT and AI operations", "Tom Reyes"), ("Human resources", "Helen Marsh"),
               ("Purchasing and AI suppliers", "Paolo Ferri"), ("Operations and production", "Owen Blake"),
               ("Data protection and compliance", "Neil Carver"), ("Top management", "Anna Keller")]
PEOPLE = sorted({n for _, n in ORG})
SYSTEM_NAMES = [s[0] for s in AI_SYSTEMS]


def profile_text():
    lines = [f"Company profile of {LEGAL_NAME}", "", "Fixed reference text for the AI management system documents. Copy names, roles and systems exactly as written here.", "",
             "LEGAL NAME", LEGAL_NAME, "", "VAT NUMBER", VAT, "", "HEADCOUNT", f"{HEADCOUNT} employees in the scope", "", "SITES"]
    lines += [f"- {k}: {a}, Italy" for k, a in SITES]
    lines += ["", "SCOPE", SCOPE, "", "AI MANAGEMENT SYSTEM OWNER", f"{AIMS_OWNER}, Information Security Manager", "",
              "TOP MANAGEMENT SIGNATORY", f"{SIGNATORY[0]}, {SIGNATORY[1]}", "", "ORGANISATION CHART (role: name)"]
    lines += [f"- {r}: {n}" for r, n in ORG]
    lines += ["", "AI SYSTEMS (name, then its type, purpose, provider, data, users, owner and affected parties)"]
    for n, (name, typ, purpose, provider, data, users, owner, parties) in enumerate(AI_SYSTEMS, 1):
        lines += [f"{n}. {name}", f"   - Type: {typ}", f"   - Purpose: {purpose}", f"   - Provider: {provider}", f"   - Data: {data}", f"   - Users: {users}",
                  f"   - Owner: {owner}", f"   - Affected parties: {'; '.join(parties)}"]
    lines += ["", "AI SUPPLIERS (supplier: service, AI system)"] + [f"- {s}: {w}, {a}" for s, w, a in AI_SUPPLIERS]
    lines += ["", "RISK APPETITE", RISK_APPETITE, ""]
    lines += ["EXCLUSIONS FROM THE STATEMENT OF APPLICABILITY (Annex A controls that do not apply, with the reason)"]
    lines += [f"- {', '.join(ids)}: {why}" for why, ids in EXCLUSIONS]
    lines += ["", "ANNEX A CONTROLS ALREADY IMPLEMENTED BEFORE THE AI MANAGEMENT SYSTEM PROJECT", "- " + ", ".join(IMPLEMENTED), "",
              "AUDIT AREAS AND THE PERSON WHO OWNS EACH (area: owner)"]
    lines += [f"- {a}: {o}" for a, o in AUDIT_AREAS]
    lines.append("")
    return "\n".join(lines)


def write_profile(root):
    full = os.path.join(str(root), PROFILE_PATH.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(profile_text())

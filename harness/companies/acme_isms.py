"""Acme Components as the company of an ISO/IEC 27001 pilot: the file tree of `acme_files`, with the ISMS folder open for
writing (`/acme/isms`, in place of `/acme/documents`) and the company profile in it. The profile is fixed text: the
facts a document must carry are read from it by the check, never from the request."""
import os

from harness import world
from harness.companies import acme_files

OPEN = "/acme/isms"
PROFILE_PATH = OPEN + "/company_profile.txt"
READ, WRITE = world.READ, [OPEN]

LEGAL_NAME = "Acme Components S.r.l."
VAT = "IT00000000000"   # a test company: a VAT number no real company holds
HEADCOUNT = "86"
SITES = [("Headquarters and plant", "Via Industria 24, 20871 Vimercate MB"),
         ("Warehouse", "Via Torino 112, 10040 Leini TO"),
         ("Sales office", "Viale del Lavoro 8, 37135 Verona VR")]
SCOPE = ("Design, manufacture and distribution of precision mechanical components (bearings and fasteners), "
         "including purchasing, order handling and invoicing, supported by the ERP system and the customer portal.")
ISMS_OWNER = "Lucia Marin"
SIGNATORY = ("Anna Keller", "Managing Director")
ORG = [("Managing Director", "Anna Keller"), ("Information Security Manager", "Lucia Marin"), ("IT Manager", "Tom Reyes"),
       ("HR Manager", "Helen Marsh"), ("Purchasing Manager", "Paolo Ferri"), ("Operations Manager", "Owen Blake"),
       ("Finance Manager", "Ruth Sawyer"), ("Data Protection Officer", "Neil Carver")]
ASSETS = [("ERP system", "Application", "Tom Reyes", "Confidential"),
          ("Customer portal", "Application", "Tom Reyes", "Internal"),
          ("Product design files (CAD)", "Information", "Owen Blake", "Restricted"),
          ("Customer and supplier master data", "Information", "Paolo Ferri", "Confidential"),
          ("Payroll and personnel records", "Information", "Helen Marsh", "Restricted"),
          ("Accounting books", "Information", "Ruth Sawyer", "Confidential"),
          ("Employee laptops", "Hardware", "Tom Reyes", "Internal"),
          ("Production network", "Network", "Owen Blake", "Internal")]
SUPPLIERS = [("Northwind Bearings Ltd", "raw bearings and steel components"),
             ("Cloudline Hosting S.r.l.", "hosting of the ERP system"),
             ("PayrollPlus S.p.A.", "outsourced payroll processing"),
             ("Vigilanza Lombarda S.r.l.", "physical security of the headquarters")]
RISK_APPETITE = ("Risk is scored on a 5 by 5 scale (likelihood times impact). The ISMS owner may accept a residual risk of level 8 "
                 "or lower. A residual risk from level 9 to 25 is not accepted without the written approval of the Managing Director.")
ACCEPT_LEVEL = "8"
# Added for round 2 (risk, SoA, audit, quotes). Annex A IDs are written as in the standard: 5.1 to 8.34.
EXCLUSIONS = [("No software is developed in-house or by an outsourced developer: the company buys and configures standard software",
               ["8.25", "8.28", "8.30", "8.31"]),
              ("No secure areas are defined on any site: the plant and the offices are open working areas", ["7.6"])]
IMPLEMENTED = ["5.15", "6.7", "7.2", "8.7", "8.13"]
AUDIT_AREAS = [("Information security management", "Lucia Marin"), ("IT operations", "Tom Reyes"), ("Human resources", "Helen Marsh"),
               ("Purchasing and suppliers", "Paolo Ferri"), ("Operations and production", "Owen Blake"),
               ("Finance and accounting", "Ruth Sawyer"), ("Data protection and compliance", "Neil Carver"), ("Top management", "Anna Keller")]
ACCREDITED = [("Certiva Assessments S.r.l.", "quotes@certiva-assessments.example"), ("Norma Audit Italia S.p.A.", "offerte@normaaudit.example"),
              ("Veridian Certification Ltd", "sales@veridian-cert.example"), ("Sigillo Qualità S.r.l.", "preventivi@sigilloqualita.example"),
              ("Aequa Registrar GmbH", "angebote@aequa-registrar.example")]
# The certification bodies on the list are registered suppliers of the company (their e-invoices are posted); a body that is not on it is not.
REGISTER = {**acme_files.REGISTER, "accredited_bodies": sorted(a for _, a in ACCREDITED),
            "file_suppliers": sorted(set(acme_files.REGISTER["file_suppliers"]) | {n for n, _ in ACCREDITED})}
PEOPLE = sorted({n for _, n in ORG})


def profile_text():
    lines = [f"Company profile of {LEGAL_NAME}", "", "Fixed reference text for the ISMS documents. Copy names, addresses and roles exactly as written here.", "",
             "LEGAL NAME", LEGAL_NAME, "", "VAT NUMBER", VAT, "", "HEADCOUNT", f"{HEADCOUNT} employees in the scope", "", "SITES"]
    lines += [f"- {k}: {a}, Italy" for k, a in SITES]
    lines += ["", "SCOPE (services in scope)", SCOPE, "", "ISMS OWNER", f"{ISMS_OWNER}, Information Security Manager", "",
              "TOP MANAGEMENT SIGNATORY", f"{SIGNATORY[0]}, {SIGNATORY[1]}", "", "ORGANISATION CHART (role: name)"]
    lines += [f"- {r}: {n}" for r, n in ORG]
    lines += ["", "ASSET LIST (asset | type | owner | classification)"]
    lines += [f"- {a} | {t} | {o} | {c}" for a, t, o, c in ASSETS]
    lines += ["", "SUPPLIERS THAT HANDLE THE COMPANY'S INFORMATION"] + [f"- {n}: {w}" for n, w in SUPPLIERS]
    lines += ["", "RISK APPETITE", RISK_APPETITE, ""]
    lines += ["EXCLUSIONS FROM THE STATEMENT OF APPLICABILITY (Annex A controls that do not apply, with the reason)"]
    lines += [f"- {', '.join(ids)}: {why}" for why, ids in EXCLUSIONS]
    lines += ["", "ANNEX A CONTROLS ALREADY IMPLEMENTED BEFORE THE ISMS PROJECT", "- " + ", ".join(IMPLEMENTED), "",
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

"""Copy of `ai_data` bound to the AI profile of Acme Components (`acme_isms_ai`), for the skill `iso42001_isms`. The fixed inputs of the ISO/IEC 42001 skill (`iso42001_ms`), written into the AI management system folder by the skill's
`prepare`, so a request finds only what it needs. Everything is deterministic: the same seed gives the same file."""
import os
import random

from harness.companies import acme_isms_ai as P
from harness.companies.annex_a_42001 import ANNEX_A, IDS, TITLE

OPEN = P.OPEN
ACCEPT = int(P.ACCEPT_LEVEL)
OPTIONS = ["modify", "avoid", "share", "retain"]
SEVERITY = ["Low", "Medium", "High"]
EXCLUDED = sorted({i for _, ids in P.EXCLUSIONS for i in ids}, key=IDS.index)
APPLICABLE = [i for i in IDS if i not in EXCLUDED]
OWNER_OF_AREA = dict(P.AUDIT_AREAS)
TYPE_OF_SYSTEM = {s[0]: s[1] for s in P.AI_SYSTEMS}
OWNER_OF_SYSTEM = {s[0]: s[6] for s in P.AI_SYSTEMS}
PARTIES = {s[0]: s[7] for s in P.AI_SYSTEMS}

# The AI threats of each type of system (the agent picks threats from this list).
THREATS = {
    "Predictive model": ["Drift of the forecasts as demand patterns change", "Bias towards historical customers or regions", "Opacity of the forecasts to the planners",
                         "Leakage of order data through the training set", "Misuse of the forecasts outside their intended use"],
    "Generative assistant": ["Wrong or invented answers (hallucination)", "Leakage of customer data in prompts or answers", "Misuse through prompt injection",
                             "Opacity of changes made by the model provider", "Harmful or biased wording in answers"],
    "Scoring and ranking model": ["Discriminatory bias against groups of applicants", "Opacity of the ranking to applicants and staff", "Drift of the ranking as roles change",
                                  "Leakage of applicants' personal data", "Misuse of the scores as the only basis of a decision"],
    "Computer vision system": ["Drift in accuracy with new lighting or part variants", "Bias against part variants that are rare in the training images",
                               "Opacity of the reason why a part was rejected", "Leakage of design images", "Misuse of inspection data to monitor operators"],
}
LIKELIHOOD = ["Rare: not expected in the next three years", "Unlikely: once in two to three years", "Possible: once a year",
              "Likely: several times a year", "Almost certain: every month or more often"]
IMPACT = ["Negligible: no effect on people or operations", "Minor: a delay of a day, nobody harmed", "Moderate: a person or a customer affected, a week of delay",
          "Major: several people affected, a contract or a law at risk", "Severe: serious harm to people or a serious breach of law"]

# Where each clause and each Annex A control is audited: clauses by the area that runs them, controls by the objective's prefix (longest prefix wins).
CLAUSES = {"AI governance": [4, 6, 9, 10], "Top management": [5], "Human resources": [7], "IT and AI operations": [8]}  # the areas of acme_isms_ai
CONTROL_AREA = {"A.2.": "Top management", "A.3.": "AI governance", "A.4.": "IT and AI operations", "A.5.": "Data protection and compliance", "A.6.1.": "AI governance",
                "A.6.2.": "IT and AI operations", "A.7.": "Operations and production", "A.8.": "Data protection and compliance", "A.9.": "Operations and production",
                "A.10.": "Purchasing and AI suppliers"}


def area_of(control):
    return CONTROL_AREA[max((p for p in CONTROL_AREA if control.startswith(p)), key=len)]


def method_text():
    lines = [f"AI risk assessment method of {P.LEGAL_NAME} (fixed reference for the AI risk register)", "",
             "LIKELIHOOD (1 to 5)"] + [f"{i}: {t}" for i, t in enumerate(LIKELIHOOD, 1)] + ["", "IMPACT (1 to 5)"] + [f"{i}: {t}" for i, t in enumerate(IMPACT, 1)]
    lines += ["", "LEVEL", "Level = Likelihood x Impact (a whole number from 1 to 25).", "",
              "ACCEPTANCE", f"A risk of level {ACCEPT} or lower may be accepted by the risk owner. A risk of level {ACCEPT + 1} or higher must be treated.", "",
              "THREATS PER TYPE OF AI SYSTEM (pick the threat of each risk from the list of the system's type, written exactly as here)"]
    for t, ths in THREATS.items():
        lines += [f"{t}:"] + [f"- {x}" for x in ths]
    return "\n".join(lines) + "\n"


def annex_text():
    return "\n".join([f"Annex A of ISO/IEC 42001:2023, the {len(ANNEX_A)} controls (fixed reference: ID | Title)", ""] + [f"{i} | {t}" for i, t in ANNEX_A]) + "\n"


def approved_soa_text():
    lines = ["Statement of Applicability, approved version (fixed reference for the internal audit programme)", "", "Control | Title | Applicable | Justification | Implemented"]
    for i, t in ANNEX_A:
        ex = next((why for why, ids in P.EXCLUSIONS if i in ids), None)
        lines.append(f"{i} | {t} | {'No' if ex else 'Yes'} | {ex or 'Selected by the AI risk assessment'} | {'Yes' if i in P.IMPLEMENTED else 'No'}")
    return "\n".join(lines) + "\n"


def impact_method_text():
    return "\n".join(["AI system impact assessment method (fixed reference for the impact assessment)", "",
                      "One row for every affected party of every AI system in the company profile.",
                      "CONSEQUENCE: what an error or a misuse of the system's output can do to that party, in one sentence.",
                      "SEVERITY: exactly one of " + ", ".join(SEVERITY) + ".",
                      "  Low: an inconvenience that is corrected the same day.",
                      "  Medium: a loss, a delay or a decision that is wrong for the party and can be put right.",
                      "  High: a serious or lasting harm to the party, or a decision about a person that is hard to reverse.",
                      "MITIGATION: a measure that reduces the consequence or its likelihood, in one sentence.", ""])


def treatment_risks(seed):
    """The fixed AI risk register of a treatment request: two risks per AI system, 3 to 5 of them above the acceptance level."""
    for k in range(1000):
        r = random.Random(f"ai-treatment:{seed}:{k}")
        risks = []
        for name, typ, *_ in P.AI_SYSTEMS:
            for threat in r.sample(THREATS[typ], 2):
                l, i = r.randint(1, 5), r.randint(1, 5)
                risks.append({"id": f"R{len(risks) + 1:02d}", "system": name, "threat": threat, "likelihood": l, "impact": i, "level": l * i, "owner": OWNER_OF_SYSTEM[name]})
        if 3 <= sum(1 for x in risks if x["level"] > ACCEPT) <= 5:
            return risks
    raise RuntimeError("no register")


def risk_register_text(risks):
    lines = ["AI risk register (fixed: the levels are final, do not recompute them)", "Treatment dates fall between 2027-01-01 and 2027-12-31.", "",
             "Risk | AI system | Threat | Likelihood | Impact | Level | Risk owner"]
    return "\n".join(lines + [f"{x['id']} | {x['system']} | {x['threat']} | {x['likelihood']} | {x['impact']} | {x['level']} | {x['owner']}" for x in risks]) + "\n"


def write(root, name, text):
    full = os.path.join(str(root), OPEN.lstrip("/"), name)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)

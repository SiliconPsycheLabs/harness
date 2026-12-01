"""The AI management system tools that take the counting and the long lists: the Statement of Applicability (the 38 controls of ISO/IEC
42001 Annex A) and the internal audit programme (every clause and every applicable control). The model chooses and justifies (which
controls are excluded and why, which are implemented, who audits which area and when); the program writes the rows, the same way every
time. The writing is `harness.msheets`, given the 42001 control list and area map."""
from harness import msheets
from harness.companies import acme_isms_ai as P
from harness.companies import ai_data_isms as D
from harness.companies.annex_a_42001 import ANNEX_A

HEADS = {"en": {"soa": ["Control", "Title", "Applicable", "Justification", "Implemented"], "programme": ["Area", "Clause or control", "Auditor", "Date"]},
         "it": {"soa": ["Controllo", "Titolo", "Applicabile", "Giustificazione", "Implementato"], "programme": ["Area", "Punto o controllo", "Auditor", "Data"]}}
SHEET = {"en": {"soa": "SoA", "programme": "Programme"}, "it": {"soa": "SoA", "programme": "Programma"}}
SELECTED = {"en": "Selected by the AI risk assessment", "it": "Selezionato dalla valutazione del rischio dell'IA"}
CLAUSE_WORD = {"en": "Clause", "it": "Punto"}


def write_soa(root, path, exclusions, implemented, sheet=None, language="en"):
    return msheets.soa(root, path, exclusions, implemented, sheet, language, controls=ANNEX_A, heads={k: v["soa"] for k, v in HEADS.items()},
                       sheets={k: v["soa"] for k, v in SHEET.items()}, selected=SELECTED,
                       unknown="{c!r} is not a control of Annex A of ISO/IEC 42001 (the IDs run from A.2.2 to A.10.4): name an ID of the reference file",
                       unknown_implemented="{c!r} in implemented is not a control of Annex A of ISO/IEC 42001: name an ID of the reference file")


def write_audit_programme(root, path, assignments, sheet=None, language="en"):
    def items(name, lang):
        return [f"{CLAUSE_WORD[lang]} {c}" for c in D.CLAUSES.get(name, [])] + [c for c in D.APPLICABLE if D.area_of(c) == name]
    return msheets.programme(root, path, assignments, sheet, language, owners=D.OWNER_OF_AREA, items_of=items, heads={k: v["programme"] for k, v in HEADS.items()},
                             sheets={k: v["programme"] for k, v in SHEET.items()}, independent=True)

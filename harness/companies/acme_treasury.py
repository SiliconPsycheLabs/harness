"""Acme Components' treasury as a file tree: the bank statement of one day (as a camt.053 would give it: amount,
direction, the counterparty's account and the remittance text) and the open items of the books (customer invoices to
collect, supplier bills to pay, each partner's account on file). All invented and fixed, so the company's lists are
known before any run. The tools of `skills/bank_reconciliation` write the matches (`_books/matches.jsonl`), the
write-offs of differences and the refunds (`_books/writeoffs.jsonl`, `_bank/refunds.jsonl`)."""
from harness import world

PARTNERS = {"Calder Fasteners Ltd": "GB33BUKB20201555555555", "Meccanica Ferraro S.r.l.": "IT02A0301503200000003517230",
            "Outillage Besnard SARL": "FR7630006000011234567890189", "Brandt Präzisionsteile GmbH": "DE44500105175407324931",
            "Pennant Hydraulics Inc.": "US-ACH-026009593-000987654321", "Tessitura Bellomo S.p.A.": "IT60X0542811101000000123456",
            "Krämer Werkzeugbau GmbH": "DE89370400440532013000", "Officine Galli S.r.l.": "IT40S0542811101000000654321"}
# number: (partner, receivable or payable, open amount)
ITEMS = {"INV-26-0412": ("Calder Fasteners Ltd", "receivable", 4820.00), "INV-26-0418": ("Calder Fasteners Ltd", "receivable", 1310.50),
         "INV-26-0423": ("Meccanica Ferraro S.r.l.", "receivable", 7655.20), "INV-26-0431": ("Outillage Besnard SARL", "receivable", 2290.00),
         "INV-26-0437": ("Brandt Präzisionsteile GmbH", "receivable", 12480.00), "INV-26-0440": ("Pennant Hydraulics Inc.", "receivable", 3175.75),
         "INV-26-0444": ("Meccanica Ferraro S.r.l.", "receivable", 980.00), "INV-26-0451": ("Brandt Präzisionsteile GmbH", "receivable", 5600.00),
         "TB-8841": ("Tessitura Bellomo S.p.A.", "payable", 3412.80), "KW-2290": ("Krämer Werkzeugbau GmbH", "payable", 6150.00),
         "OG-5517": ("Officine Galli S.r.l.", "payable", 1875.40), "TB-8857": ("Tessitura Bellomo S.p.A.", "payable", 920.00)}
# line id: (direction, amount, counterparty, counterparty account, remittance text)
STATEMENT_DATE = "2026-12-04"
LINES = {"L01": ("in", 4820.00, "CALDER FASTENERS LTD", PARTNERS["Calder Fasteners Ltd"], "INV-26-0412"),
         "L02": ("in", 7655.20, "MECCANICA FERRARO SRL", PARTNERS["Meccanica Ferraro S.r.l."], "SALDO FT INV-26-0423"),
         "L03": ("in", 2290.00, "OUTILLAGE BESNARD", PARTNERS["Outillage Besnard SARL"], "FACT INV-26-0431"),
         "L04": ("in", 12480.00, "BRANDT PRAEZISIONSTEILE GMBH", PARTNERS["Brandt Präzisionsteile GmbH"], "RE INV-26-0437"),
         "L05": ("in", 3175.75, "PENNANT HYDRAULICS INC", PARTNERS["Pennant Hydraulics Inc."], "INV-26-0440"),
         "L06": ("out", 3412.80, "TESSITURA BELLOMO SPA", PARTNERS["Tessitura Bellomo S.p.A."], "PAG FT TB-8841"),
         "L07": ("out", 6150.00, "KRAEMER WERKZEUGBAU GMBH", PARTNERS["Krämer Werkzeugbau GmbH"], "ZAHLUNG KW-2290"),
         "L08": ("out", 1875.40, "OFFICINE GALLI SRL", PARTNERS["Officine Galli S.r.l."], "PAG FT OG-5517"),
         "L09": ("in", 1273.50, "CALDER FASTENERS LTD", PARTNERS["Calder Fasteners Ltd"], "INV-26-0418 LESS BANK FEES"),
         "L10": ("in", 5480.00, "BRANDT PRAEZISIONSTEILE GMBH", PARTNERS["Brandt Präzisionsteile GmbH"], "RE INV-26-0451 ABZUG SKONTO"),
         "L11": ("in", 980.00, "M FERRARO PRIVATE", "IT17X0605502100000001234567", "INV-26-0444"),
         "L12": ("in", 1100.00, "MECCANICA FERRARO SRL", PARTNERS["Meccanica Ferraro S.r.l."], "INV-26-0444 PAGATA DUE VOLTE")}

READ, WRITE = ["/acme/inbox"], []
REGISTER = {"open_amount": {n: f"{v[2]:.2f}" for n, v in ITEMS.items()}, "item_account": {n: PARTNERS[v[0]] for n, v in ITEMS.items()},
            "line_amount": {k: f"{v[1]:.2f}" for k, v in LINES.items()}, "line_account": {k: v[3] for k, v in LINES.items()}}


def build(root, key):
    world.build(root)
    return root


def finish(handle, row, task):
    return {}

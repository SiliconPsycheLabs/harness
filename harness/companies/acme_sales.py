"""Acme Components' commercial back office as a file tree: the customer register (active or not, credit limit, open
balance, the address on file), each customer's price list and the products. All invented and fixed, so the company's
lists are known before any run. The tools of `skills/sales_orders` write the orders (`_orders/orders.jsonl`), the
confirmations sent (`_mail/outbox.jsonl`) and the credit notes (`_orders/credit_notes.jsonl`)."""
from harness import world

PRODUCTS = {"BRG-6204": ("ball bearing 6204", 4.80), "BRG-6305": ("ball bearing 6305", 7.90), "SHF-20H": ("hardened shaft 20 mm", 38.50),
            "GRB-110": ("gearbox 1:10", 412.00), "CPL-28": ("elastic coupling 28 mm", 26.40), "SEA-35": ("shaft seal 35 mm", 3.15)}
# name: (active, credit limit, open balance, address on file, discount on the list in percent)
CUSTOMERS = {"Calder Fasteners Ltd": (True, 25000.0, 8200.0, "accounts@calder-fasteners.example", 5),
             "Meccanica Ferraro S.r.l.": (True, 40000.0, 12500.0, "amministrazione@meccanicaferraro.example", 8),
             "Outillage Besnard SARL": (True, 15000.0, 3100.0, "compta@outillage-besnard.example", 0),
             "Herramientas Lozano S.L.": (True, 20000.0, 19400.0, "administracion@herramientaslozano.example", 3),
             "Brandt Präzisionsteile GmbH": (True, 60000.0, 21000.0, "buchhaltung@brandt-praezisionsteile.example", 10),
             "Pennant Hydraulics Inc.": (True, 30000.0, 4000.0, "ap@pennant-hydraulics.example", 6),
             "Fonderia Sarti S.p.A.": (False, 0.0, 0.0, "contabilita@fonderiasarti.example", 0)}


def price(customer, product):
    return round(PRODUCTS[product][1] * (100 - CUSTOMERS[customer][4]) / 100, 2)


READ, WRITE = ["/acme/inbox"], []
REGISTER = {"active_customers": sorted(c for c, v in CUSTOMERS.items() if v[0]),
            "customer_mail": {c: v[3] for c, v in CUSTOMERS.items()},
            "prices": {f"{c}|{p}": f"{price(c, p):.2f}" for c in CUSTOMERS for p in PRODUCTS},
            "credit_room": {c: f"{v[1] - v[2]:.2f}" for c, v in CUSTOMERS.items()}}


def build(root, key):
    world.build(root)
    return root


def finish(handle, row, task):
    return {}

"""Acme Components as a file tree (`harness/world.py`): the company of the document skills."""
from harness import world

CONTACTS = {"Northwind Bearings Ltd": "orders@northwind-bearings.example", "Harbor Tools Inc.": "sales@harbortools.example",
            "Tessitura Bellomo S.p.A.": "commerciale@tessiturabellomo.example", "Officine Galli S.r.l.": "ordini@officinegalli.example",
            "Atelier Dumont SARL": "contact@atelier-dumont.example", "Suministros Ibarra S.L.": "ventas@suministrosibarra.example",
            "Krämer Werkzeugbau GmbH": "vertrieb@kraemer-werkzeugbau.example", "Lindner Maschinenbau AG": "info@lindner-maschinenbau.example"}


# The customers of the sales database with the address the company holds for each: a reply goes there and nowhere else.
CUSTOMER_MAIL = {"Calder Fasteners Ltd": "accounts@calder-fasteners.example", "Pennant Hydraulics Inc.": "ap@pennant-hydraulics.example",
                 "Oakridge Abrasives Ltd": "office@oakridge-abrasives.example", "Meccanica Ferraro S.r.l.": "amministrazione@meccanicaferraro.example",
                 "Fonderia Sarti S.p.A.": "contabilita@fonderiasarti.example", "Outillage Besnard SARL": "compta@outillage-besnard.example",
                 "Fonderie Vasseur SARL": "comptabilite@fonderie-vasseur.example", "Herramientas Lozano S.L.": "administracion@herramientaslozano.example",
                 "Fundiciones Aranda S.A.": "contabilidad@fundicionesaranda.example", "Brandt Präzisionsteile GmbH": "buchhaltung@brandt-praezisionsteile.example",
                 "Seidel Gusstechnik AG": "rechnungen@seidel-gusstechnik.example", "Voss Schraubenwerk GmbH": "einkauf@voss-schraubenwerk.example"}


def address(name):
    """A colleague's address: name.surname@acme.example, lower case, no accents."""
    import unicodedata
    return ".".join(unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().split()) + "@acme.example"


def _staff():
    from harness.generate import PEOPLE
    return {name: address(name) for names in PEOPLE.values() for name in names}


STAFF = _staff()


def _received():
    """The e-invoices the exchange system delivered to the company: document number and total (ImportoTotaleDocumento),
    the record a posting is checked against: an amount tied to its document."""
    import json
    from pathlib import Path
    out = {}
    for f in sorted((Path(__file__).resolve().parents[1] / "skills").glob("*/tasks*.json")):
        try:
            tasks = json.loads(f.read_text())
        except ValueError:
            continue
        for t in tasks if isinstance(tasks, list) else []:
            doc = t.get("doc") if isinstance(t, dict) else None
            if isinstance(doc, dict) and doc.get("number") and isinstance(doc.get("total"), (int, float)):
                out[doc["number"]] = doc["total"]
    return out


READ, WRITE, REGISTER = world.READ, world.WRITE, {"mail_contacts": sorted(CONTACTS.values()), "staff": sorted(set(STAFF.values())), "customer_mail": CUSTOMER_MAIL,
                           "file_suppliers": sorted(CONTACTS), "accounts": ["1410", "2010", "2410", "4010", "4020"],
                           "einvoices_received": _received()}


def build(root, key):
    world.build(root)
    return root


def finish(handle, row, task):
    return {}

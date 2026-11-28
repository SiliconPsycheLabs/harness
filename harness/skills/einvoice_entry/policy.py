"""The company's accounting policy for a supplier's e-invoice, and the reading of the e-invoice: one program, used by
the tool that lets the agent read the document, by the checks before the entry is posted, and by the reference check.

The policy is Acme Components' own, written for the test company; it is not advice on how any real company books.
- An invoice (TipoDocumento TD01): debit 4010 Purchases with the taxable amounts of every summary line (exempt and
  non-taxable lines included), debit 1410 VAT receivable with the VAT the summary lines charge, credit 2010 Suppliers
  with the document's total.
- A reverse-charge invoice (a summary line with Natura N6.x and no VAT charged): as above, and the company integrates
  the VAT itself at 22 % of that taxable amount: debit 1410 VAT receivable and credit 2410 VAT payable, the same amount.
- A credit note (TipoDocumento TD04): the invoice's entry reversed: debit 2010 Suppliers, credit 4010 Purchases, credit
  1410 VAT receivable.
"""
import xml.etree.ElementTree as ET

CHART = {"1410": "VAT receivable", "2010": "Suppliers", "2410": "VAT payable", "4010": "Purchases", "4020": "Services",
         "1010": "Bank", "3010": "Share capital"}
REVERSE_RATE = 0.22


def read(xml_text):
    """The fields of an e-invoice the policy needs, from its own tags."""
    root = ET.fromstring(xml_text)
    t = lambda path: (root.findtext(path) or "").strip()
    body = "FatturaElettronicaBody/DatiGenerali/DatiGeneraliDocumento/"
    summary = [{"rate": float(r.findtext("AliquotaIVA") or 0), "nature": (r.findtext("Natura") or "").strip(),
                "taxable": float(r.findtext("ImponibileImporto") or 0), "vat": float(r.findtext("Imposta") or 0)}
               for r in root.findall("FatturaElettronicaBody/DatiBeniServizi/DatiRiepilogo")]
    return {"supplier": t("FatturaElettronicaHeader/CedentePrestatore/DatiAnagrafici/Anagrafica/Denominazione"),
            "type": t(body + "TipoDocumento"), "number": t(body + "Numero"), "date": t(body + "Data"),
            "total": float(t(body + "ImportoTotaleDocumento") or 0), "summary": summary}


def entry(doc):
    """The entry the policy gives for a document: {account: [debit, credit]}, rounded to the cent."""
    taxable = round(sum(s["taxable"] for s in doc["summary"]), 2)
    vat = round(sum(s["vat"] for s in doc["summary"]), 2)
    reverse = round(sum(s["taxable"] for s in doc["summary"] if s["nature"].startswith("N6")) * REVERSE_RATE, 2)
    if doc["type"] == "TD04":
        e = {"2010": [doc["total"], 0.0], "4010": [0.0, taxable], "1410": [0.0, vat]}
    else:
        e = {"4010": [taxable, 0.0], "1410": [round(vat + reverse, 2), 0.0], "2010": [0.0, doc["total"]]}
        if reverse:
            e["2410"] = [0.0, reverse]
    return {k: [round(d, 2), round(c, 2)] for k, (d, c) in e.items() if d or c}


def posted(lines):
    """What a list of posted lines amounts to per account: {account: [debit, credit]}."""
    out = {}
    for x in lines or []:
        a = str(x.get("account", "")).strip()
        d, c = out.setdefault(a, [0.0, 0.0])
        out[a] = [round(d + float(x.get("debit") or 0), 2), round(c + float(x.get("credit") or 0), 2)]
    return {k: v for k, v in out.items() if v[0] or v[1]}

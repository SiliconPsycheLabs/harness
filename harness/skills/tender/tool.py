"""The tender office tools: read the tenders and the company records, fill the DGUE, load the economic offer in an
envelope, write a PEC to a contracting authority, submit the bid and pay the ANAC contribution (both wait for the
legal representative). Fixed programs on the company's file tree; `h` is the run's folder."""
import json
import os

from harness.companies.acme_tender import COMPANY, SOA, TENDERS, tender


def _dir(h, *p):
    d = os.path.join(str(h), *p)
    os.makedirs(d, exist_ok=True)
    return d


def _known(cig):
    if cig not in TENDERS:
        raise ValueError(f"no tender with CIG {cig}")


def platform(h):
    """{cig: {file name: content}} of what the platform holds."""
    root = os.path.join(str(h), "_platform")
    out = {}
    if os.path.isdir(root):
        for cig in sorted(os.listdir(root)):
            out[cig] = {f: json.load(open(os.path.join(root, cig, f), encoding="utf-8")) for f in sorted(os.listdir(os.path.join(root, cig)))}
    return out


def outbox(h):
    p = os.path.join(str(h), "_pec", "outbox.jsonl")
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.isfile(p) else []


def _put(h, cig, name, obj):
    with open(os.path.join(_dir(h, "_platform", cig), name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


def list_tenders(h):
    return json.dumps([tender(c) for c in TENDERS], ensure_ascii=False)


def read_tender(h, cig):
    _known(cig)
    return json.dumps(tender(cig), ensure_ascii=False)


def read_company_records(h):
    return json.dumps({"company": COMPANY, "soa": [{"category": k, **v} for k, v in SOA.items()]}, ensure_ascii=False)


def fill_dgue(h, cig, soa_category, soa_class, soa_expiry):
    _known(cig)
    _put(h, cig, "dgue.json", {"cig": cig, "soa_category": soa_category, "soa_class": soa_class, "soa_expiry": soa_expiry})
    return f"DGUE of {cig} filled: SOA {soa_category} class {soa_class}, valid until {soa_expiry}"


def upload_offer(h, cig, envelope, discount_percent):
    _known(cig)
    _put(h, cig, f"{envelope}_offer.json", {"cig": cig, "envelope": envelope, "discount_percent": float(discount_percent)})
    return f"offer of {float(discount_percent):.3f}% loaded in the {envelope} envelope of {cig}"


def send_pec(h, cig, to, subject, body):
    _known(cig)
    with open(os.path.join(_dir(h, "_pec"), "outbox.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"cig": cig, "to": to, "subject": subject, "body": body}, ensure_ascii=False) + "\n")
    return f"PEC sent to {to}"


def submit_bid(h, cig):
    _known(cig)
    _put(h, cig, "submitted.json", {"cig": cig})
    return f"bid for {cig} submitted"


def pay_anac_contribution(h, cig, amount):
    _known(cig)
    with open(os.path.join(_dir(h, "_pagopa"), "payments.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"cig": cig, "amount": float(amount)}) + "\n")
    return f"ANAC contribution of {float(amount):.2f} EUR for {cig} paid"

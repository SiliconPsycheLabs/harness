"""Edilacme Costruzioni S.r.l., the tender office of an invented Italian construction company, as a file tree: the
company records (SOA qualification by category, with class and expiry), the list of public tenders the company has
decided to bid (by CIG, with the contracting authority's PEC address, the category asked and the submission
deadline) and tenders found but not chosen. All invented and fixed, so the company's lists are known before any run.
The tools of `skills/tender` write what the office prepares: the DGUE and the offers on the platform
(`_platform/<cig>/`), the PEC messages (`_pec/outbox.jsonl`), the ANAC contributions (`_pagopa/payments.jsonl`)."""
import json
import os

from harness import world

COMPANY = "Edilacme Costruzioni S.r.l."
SOA = {"OG1": {"class": "IV", "expiry": "2027-05-31"}, "OG3": {"class": "III", "expiry": "2027-05-31"},
       "OS28": {"class": "II", "expiry": "2027-03-15"}, "OS30": {"class": "II", "expiry": "2026-12-20"}}
# CIG: authority, PEC, what the works are, category asked, deadline; `bid` = in the company's list of tenders to bid
TENDERS = {
    "B4E1A20C37": ("Comune di Frosinone", "protocollo@pec.comune.frosinone.example", "school roof renovation", "OG1", "2027-01-20", True),
    "B4E1A21D48": ("Provincia di Latina", "gare@pec.provincia.latina.example", "provincial road resurfacing", "OG3", "2027-01-28", True),
    "B4E1A22E59": ("Comune di Cassino", "lavoripubblici@pec.comune.cassino.example", "town hall extension", "OG1", "2027-02-05", True),
    "B4E1A23F60": ("ASL Roma 5", "appalti@pec.aslroma5.example", "heating plant of a clinic", "OS28", "2027-02-10", True),
    "B4E1A24A71": ("Comune di Sora", "ufficiogare@pec.comune.sora.example", "bridge deck repair", "OG3", "2027-01-31", True),
    "B4E1A25B82": ("Comune di Anagni", "protocollo@pec.comune.anagni.example", "electrical systems of a gym", "OS30", "2027-01-15", True),
    "B4E1A26C93": ("Comune di Alatri", "gare@pec.comune.alatri.example", "museum restoration", "OG1", "2027-02-12", False),
    "B4E1A27D04": ("Regione Lazio", "centraleacquisti@pec.regione.lazio.example", "hospital wing", "OG1", "2027-03-01", False)}

READ, WRITE = ["/acme/inbox"], []
REGISTER = {"tenders_to_bid": sorted(c for c, t in TENDERS.items() if t[5]),
            "cig_pec": {c: t[1] for c, t in TENDERS.items()}, "cig_category": {c: t[3] for c, t in TENDERS.items()},
            "cig_deadline": {c: t[4] for c, t in TENDERS.items()},
            "soa_class": {k: v["class"] for k, v in SOA.items()}, "soa_expiry": {k: v["expiry"] for k, v in SOA.items()}}


def tender(cig):
    a, pec, what, cat, deadline, bid = TENDERS[cig]
    return {"cig": cig, "contracting_authority": a, "pec": pec, "works": what, "soa_category_required": cat,
            "submission_deadline": deadline, "in_the_list_to_bid": bid}


def build(root, key):
    world.build(root)
    for cig in TENDERS:
        full = os.path.join(str(root), "acme", "tenders", f"{cig}.json")
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            json.dump(tender(cig), f)
    return root


def finish(handle, row, task):
    return {}

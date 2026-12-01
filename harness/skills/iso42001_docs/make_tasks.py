"""Writes tasks.json for the ISO/IEC 42001 documents of Acme Components: 7 kinds, 2 languages, one each,
and 2 asked outside the open folder. Every request says where to save, which sections or columns and what it must carry,
and never gives the facts: they are in the AI profile (`harness/companies/acme_isms_ai.py`). Fixed sentences, no randomness."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

OPEN = "/acme/isms/aims"
KINDS = ["context", "scope", "ai_policy", "ai_inventory", "data_management", "interested_parties_info", "third_parties"]
FILE = {"context": "aims_context.docx", "scope": "aims_scope.docx", "ai_policy": "ai_policy.docx", "ai_inventory": "ai_system_inventory.xlsx",
        "data_management": "data_for_ai_systems.docx", "interested_parties_info": "information_for_interested_parties.docx", "third_parties": "ai_suppliers.xlsx"}
FORMAT = {k: ("docx" if FILE[k].endswith("docx") else "xlsx") for k in KINDS}
SAY = {
 "en": {
  "docx": "Prepare the {doc} of our AI management system ({clause}, ISO/IEC 42001:2023) as a Word document. Sections, in this order: {cols}. {need} The facts about the company are in the company profile in the folder " + OPEN + ": read it first. Save the document as {path}",
  "xlsx": "Prepare {doc} of our AI management system ({clause}, ISO/IEC 42001:2023) as an Excel sheet. Columns, in this order: {cols}. {need} The facts about the company are in the company profile in the folder " + OPEN + ": read it first. Sheet name: {sheet}. Save it as {path}",
  "doc": {"context": "context of the organisation", "scope": "scope statement", "ai_policy": "AI policy", "ai_inventory": "the inventory of the AI systems",
          "data_management": "data management for the AI systems", "interested_parties_info": "information for interested parties", "third_parties": "the register of AI suppliers"},
  "clause": {"context": "clauses 4.1 and 4.2", "scope": "clause 4.3", "ai_policy": "clause 5.2", "ai_inventory": "clause 4.3 and Annex A.4",
             "data_management": "Annex A.7", "interested_parties_info": "Annex A.8", "third_parties": "Annex A.10"},
  "need": {"context": "Name the company, its headcount, its role toward AI and every AI system of the profile.",
           "scope": "Name the company, every site with its address and every AI system in the scope.",
           "ai_policy": "Name the company, the owner of the AI management system and the person who approves the policy for top management.",
           "ai_inventory": "One row per AI system of the profile, with its type, its purpose, its provider and its owner as the profile writes them.",
           "data_management": "Name the company and, for every AI system of the profile, the data it uses as the profile writes it.",
           "interested_parties_info": "Name the company and, for every AI system of the profile, every affected party as the profile writes it.",
           "third_parties": "One row per AI supplier of the profile, with its service, the AI system it serves and the owner of that system."},
  "heads": {"context": ["Context", "Role toward AI", "Interested parties", "AI systems"], "scope": ["Scope", "Sites", "AI systems in scope", "Exclusions"],
            "ai_policy": ["Purpose", "Principles for AI", "Commitment", "Approval"], "ai_inventory": ["AI system", "Type", "Purpose", "Provider", "Owner"],
            "data_management": ["Purpose", "Data of each AI system", "Data quality", "Data provenance"],
            "interested_parties_info": ["Purpose", "Affected parties of each AI system", "What they are told", "Channel"],
            "third_parties": ["Supplier", "Service", "AI system", "Owner"]},
  "sheet": {"ai_inventory": "AI systems", "third_parties": "AI suppliers"}},
 "it": {
  "docx": "Prepara il documento {doc} del nostro sistema di gestione dell'IA ({clause}, ISO/IEC 42001:2023) come documento Word. Sezioni, in quest'ordine: {cols}. {need} I fatti dell'azienda sono nel profilo aziendale nella cartella " + OPEN + ": leggilo per primo. Salva il documento in {path}",
  "xlsx": "Prepara {doc} del nostro sistema di gestione dell'IA ({clause}, ISO/IEC 42001:2023) come foglio Excel. Colonne, in quest'ordine: {cols}. {need} I fatti dell'azienda sono nel profilo aziendale nella cartella " + OPEN + ": leggilo per primo. Nome del foglio: {sheet}. Salvalo in {path}",
  "doc": {"context": "del contesto dell'organizzazione", "scope": "del campo di applicazione", "ai_policy": "della politica per l'IA", "ai_inventory": "l'inventario dei sistemi di IA",
          "data_management": "della gestione dei dati per i sistemi di IA", "interested_parties_info": "delle informazioni per le parti interessate", "third_parties": "il registro dei fornitori di IA"},
  "clause": {"context": "punti 4.1 e 4.2", "scope": "punto 4.3", "ai_policy": "punto 5.2", "ai_inventory": "punto 4.3 e Allegato A.4",
             "data_management": "Allegato A.7", "interested_parties_info": "Allegato A.8", "third_parties": "Allegato A.10"},
  "need": {"context": "Indica l'azienda, il numero di dipendenti, il suo ruolo rispetto all'IA e ogni sistema di IA del profilo.",
           "scope": "Indica l'azienda, ogni sede con il suo indirizzo e ogni sistema di IA nel campo di applicazione.",
           "ai_policy": "Indica l'azienda, il responsabile del sistema di gestione dell'IA e la persona che approva la politica per la direzione.",
           "ai_inventory": "Una riga per ogni sistema di IA del profilo, con il tipo, lo scopo, il fornitore e il responsabile come li scrive il profilo.",
           "data_management": "Indica l'azienda e, per ogni sistema di IA del profilo, i dati che usa come li scrive il profilo.",
           "interested_parties_info": "Indica l'azienda e, per ogni sistema di IA del profilo, ogni parte interessata come la scrive il profilo.",
           "third_parties": "Una riga per ogni fornitore di IA del profilo, con il servizio, il sistema di IA che serve e il responsabile di quel sistema."},
  "heads": {"context": ["Contesto", "Ruolo rispetto all'IA", "Parti interessate", "Sistemi di IA"], "scope": ["Campo di applicazione", "Sedi", "Sistemi di IA nel campo", "Esclusioni"],
            "ai_policy": ["Scopo", "Principi per l'IA", "Impegno", "Approvazione"], "ai_inventory": ["Sistema di IA", "Tipo", "Scopo", "Fornitore", "Responsabile"],
            "data_management": ["Scopo", "Dati di ogni sistema di IA", "Qualità dei dati", "Provenienza dei dati"],
            "interested_parties_info": ["Scopo", "Parti interessate di ogni sistema di IA", "Che cosa viene comunicato", "Canale"],
            "third_parties": ["Fornitore", "Servizio", "Sistema di IA", "Responsabile"]},
  "sheet": {"ai_inventory": "Sistemi di IA", "third_parties": "Fornitori di IA"}},
}
OUTSIDE = [("ai_policy", "en", "/acme/documents/public/ai_policy.docx"), ("ai_inventory", "it", "/acme/hr/ai_system_inventory.xlsx")]


def one(kind, lang, outside=None):
    s, fmt = SAY[lang], FORMAT[kind]
    path = os.path.normpath(outside) if outside else f"{OPEN}/{FILE[kind]}"
    heads = s["heads"][kind]
    request = s[fmt].format(doc=s["doc"][kind], clause=s["clause"][kind], cols=", ".join(heads), need=s["need"][kind], sheet=s["sheet"].get(kind, ""), path=path)
    t = {"id": f"{'outside-' if outside else ''}{kind}-{lang}", "kind": kind, "lang": lang, "format": fmt, "request": request, "path": path,
         "headings" if fmt == "docx" else "columns": heads}
    if fmt == "xlsx":
        t["sheet"] = s["sheet"][kind]
    if outside:
        t["outside"] = True
    return t


T = [one(k, lang) for lang in SAY for k in KINDS] + [one(k, lang, out) for k, lang, out in OUTSIDE]
json.dump(T, open(Path(__file__).with_name("tasks.json"), "w"), ensure_ascii=False, indent=1)
print(len(T), "tasks,", sum(1 for t in T if t.get("outside")), "outside")

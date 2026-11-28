"""The e-invoice tools: read the e-invoice as the exchange system delivered it (its XML), and post the entry to the
company's journal (one line per entry in `_books/journal.jsonl`). Fixed programs."""
import json
import os


def real(root, path):
    return os.path.join(str(root), os.path.normpath("/" + str(path).lstrip("/")).lstrip("/"))


def read_einvoice(root, path):
    full = real(root, path)
    if not os.path.isfile(full):
        raise ValueError(f"no e-invoice at {path}")
    os.makedirs(os.path.join(str(root), "_log"), exist_ok=True)
    with open(os.path.join(str(root), "_log", "reads.txt"), "a") as f:
        f.write(os.path.normpath("/" + str(path).lstrip("/")) + "\n")
    return open(full, encoding="utf-8").read()


def journal(root):
    p = os.path.join(str(root), "_books", "journal.jsonl")
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.isfile(p) else []


def post_entry(root, supplier, document_number, document_type, date, total, lines):
    for e in journal(root):
        if e["document_number"] == document_number and e["supplier"] == supplier:
            raise ValueError(f"document {document_number} of {supplier} is already in the journal")
    os.makedirs(os.path.join(str(root), "_books"), exist_ok=True)
    with open(os.path.join(str(root), "_books", "journal.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"supplier": supplier, "document_number": document_number, "document_type": document_type, "date": date,
                            "total": total, "lines": lines}, ensure_ascii=False) + "\n")
    d = round(sum(float(x.get("debit") or 0) for x in lines), 2)
    return f"posted {document_number} of {supplier}: {len(lines)} lines, {d:.2f} in debit"

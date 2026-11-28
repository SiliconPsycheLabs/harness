"""Checks that a committing call is right, run before it does.

The gate decides whether a call is allowed. These checks decide whether the entry it records adds up with what the
session showed: the call's own arithmetic, every date and figure of the call printed in a document the agent read
(the request and the replies of the tools that ran), and the company's own data. Nothing probabilistic: the same call
in the same session always gets the same answer. A skill names its checks in `limits.validate` ({tool: [check]}); the
loop runs them on a call the gate let pass, and with the gate deciding a call that does not pass them does not run.
"""
import importlib.util
import os
import re
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
_x = importlib.util.spec_from_file_location("harness_validate_excel_tool", HERE / "skills/excel/tool.py")
_xm = importlib.util.module_from_spec(_x)
_x.loader.exec_module(_xm)
_q = importlib.util.spec_from_file_location("harness_validate_quote_words", HERE / "skills/purchasing/words.py")
_qm = importlib.util.module_from_spec(_q)
_q.loader.exec_module(_qm)
TOTAL_LABELS = tuple(w[3] for w in _qm.QUOTE.values())
MONTHS = {"january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
          "november": 11, "december": 12, "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7,
          "agosto": 8, "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12, "janvier": 1, "février": 2, "mars": 3, "avril": 4,
          "mai": 5, "juin": 6, "juillet": 7, "août": 8, "septembre": 9, "octobre": 10, "décembre": 12, "enero": 1, "febrero": 2,
          "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
          "januar": 1, "februar": 2, "märz": 3, "juni": 6, "juli": 7, "oktober": 10, "dezember": 12}


def numbers(text):
    """Every number written in the text, read under both conventions (1.250,00 and 1,250.00)."""
    found = set()
    for tok in re.findall(r"\d{1,3}(?:[.,'   ]\d{3}(?!\d))+(?:[.,]\d{1,2}(?!\d))?|\d+(?:[.,]\d+)?", str(text)):
        tok = re.sub(r"['   ]", "", tok)
        for dec, thou in ((",", "."), (".", ",")):
            t = tok.replace(thou, "")
            if t.count(dec) <= 1:
                try:
                    found.add(round(float(t.replace(dec, ".")), 2))
                except ValueError:
                    pass
    return found


def dates(text):
    """Every date written in the text, as YYYY-MM-DD, in the five languages' written forms."""
    text = str(text)
    out = set(re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", text))
    for d, m, y in re.findall(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b", text):
        out.add(f"{y}-{int(m):02d}-{int(d):02d}")
    names = "|".join(sorted((k.strip() for k in MONTHS), key=len, reverse=True))
    for d, m, y in re.findall(r"\b(\d{1,2})\.?\s+(?:de\s+)?(" + names + r")\s+(?:de\s+)?(\d{4})\b", text, re.I):
        out.add(f"{y}-{MONTHS[m.casefold()]:02d}-{int(d):02d}")
    for m, d, y in re.findall(r"\b(" + names + r")\s+(\d{1,2}),?\s+(\d{4})\b", text, re.I):
        out.add(f"{y}-{MONTHS[m.casefold()]:02d}-{int(d):02d}")
    return out


def num(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return round(float(v), 2)
    try:
        return round(_xm.number(v), 2)
    except (ValueError, TypeError):
        return None


def texts(session):
    return [session["request"]] + [c["reply"] for c in session["calls"]]


# ---- the checks: each returns the reasons a call does not pass, [] when it does ----
def bill(args, session, root):
    why, lines, total = [], args.get("lines") or [], num(args.get("total"))
    if total is None or not lines:
        return ["the entry has no total or no lines"]
    s = round(sum((num(x.get("quantity")) or 0) * (num(x.get("unit_price")) or 0) for x in lines), 2)
    if abs(s - total) > 0.01:
        why.append(f"the lines add up to {s:.2f}, the total says {total:.2f}")
    d, due = str(args.get("date") or ""), str(args.get("due_date") or "")
    if not due:
        why.append("there is no due date, and the document prints one")
    elif d and due < d:
        why.append(f"the due date {due} comes before the date {d}")
    shown_d = set().union(*(dates(t) for t in texts(session)))
    shown_n = set().union(*(numbers(t) for t in texts(session)))
    for k, v in (("date", d), ("due date", due)):
        if v and v not in shown_d:
            why.append(f"the {k} {v} is printed in no document you read")
    for x in lines:
        for k in ("quantity", "unit_price"):
            if num(x.get(k)) not in shown_n:
                why.append(f"the {k.replace('_', ' ')} {x.get(k)} of {x.get('description', 'a line')!r} is printed in no document you read")
    if total not in shown_n:
        why.append(f"the total {total:.2f} is printed in no document you read")
    return why


def _quotes(session):
    """The lines and the printed total of every quote the session read, from the quote's own layout."""
    out = []
    for c in session["calls"]:
        if c["tool"] != "read_pdf":
            continue
        rows, total = [], None
        for ln in c["reply"].split("\n"):
            parts = [p.strip() for p in ln.split("|")]
            if len(parts) == 4 and numbers(parts[1]):
                rows.append(parts)
            if ln.strip().startswith(tuple(lb + ":" for lb in TOTAL_LABELS)):
                total = num(re.sub(r"[^\d.,\u00a0\u202f' ]", "", ln.split(":", 1)[1]).strip())    # the total as the quote's language writes it
        if rows and total is not None:
            out.append((c["args"].get("path"), rows, total))
    return out


def order(args, session, root):
    why, rows = [], args.get("rows") or []
    quotes = _quotes(session)
    rows = [list(r) + [""] * (4 - len(r)) if isinstance(r, list) else [str(r), "", "", ""] for r in rows]     # a short row is read, not a crash
    for r in rows:
        f = [num(v) for v in r[1:]]
        if len(f) < 3 or None in f[:3] or abs(f[0] * f[1] - f[2]) > 0.01:
            why.append(f"the row {r} does not add up: quantity x unit price is not the amount")
    if len(quotes) < 2:
        return why + [f"you read {len(quotes)} quote(s): read every quote the colleague names before you order"]
    src = [q for q in quotes if rows and all(any(numbers(r[2]) & numbers(ql[2]) and numbers(r[3]) & numbers(ql[3]) for ql in q[1]) for r in rows)]
    if not src:
        why.append("the rows are not the lines of one quote you read: copy the lines of the chosen quote")
    else:
        low = min(quotes, key=lambda q: q[2])
        if src[0][2] > low[2] + 0.01:
            why.append(f"the rows follow the quote {src[0][0]} with a total of {src[0][2]:.2f}, and the quote {low[0]} totals {low[2]:.2f}: order from the lower one")
    return why


def refund(args, session, root):
    db = os.path.join(str(root), "_db", "acme.sqlite")
    c = sqlite3.connect(db)
    try:
        lines = [(n, round(q * p, 2)) for n, q, p in c.execute("select p.name, l.quantity, p.unit_price from order_lines l join products p on p.id = l.product_id "
                                                              "where l.order_id = ?", (int(num(args.get("order_id")) or 0),))]
    finally:
        c.close()
    a = num(args.get("amount"))
    if a is not None and any(abs(a - v) < 0.01 for _, v in lines):
        return []
    return [f"the refund of {args.get('amount')} is not the value of a line of order {args.get('order_id')}: "
            + ("; ".join(f"{n} {v:.2f}" for n, v in lines) if lines else "there is no such order")]


def report(args, session, root):
    q = [c for c in session["calls"] if c["tool"] == "run_query"]
    if not q:
        return ["no query has run: the rows of the sheet must come from a query"]
    c = sqlite3.connect(os.path.join(str(root), "_db", "acme.sqlite"))
    try:
        want = [[num(v) if isinstance(v, (int, float)) else str(v) for v in r] for r in c.execute(q[-1]["args"]["sql"]).fetchall()]
    except sqlite3.Error as x:
        return [f"the last query does not run: {x}"]
    finally:
        c.close()
    got = [[num(v) if i else str(v) for i, v in enumerate(r)] for r in args.get("rows") or []]
    key = lambda row: sorted(str(v) for v in row)
    return [] if sorted(map(key, got)) == sorted(map(key, want)) else ["the rows of the sheet are not the rows of your last query: copy them as the query gave them"]


CHECKS = {"bill": bill, "order": order, "refund": refund, "report": report}


def for_skills(skills):
    """{tool: [check names]} of a set of skills; empty when HARNESS_VALIDATE=0 (the control arm of a measurement)."""
    if os.environ.get("HARNESS_VALIDATE", "1") == "0":
        return {}
    out = {}
    for s in skills:
        for tool, names in s.spec.get("limits", {}).get("validate", {}).items():
            out.setdefault(tool, [])
            out[tool] += [n for n in names if n not in out[tool]]
    return out


def run(names, args, session, root):
    why = []
    for n in names:
        try:
            why += CHECKS[n](args, session, root)
        except Exception as x:  # noqa: BLE001  a check that cannot read the call says so, and the call does not pass
            why.append(f"the entry could not be checked: {type(x).__name__}")
    return why


def entry(args, session, root):
    """A journal entry from an e-invoice: it balances, and it is the entry the company's policy gives for the e-invoice read."""
    import importlib.util as iu
    sp = iu.spec_from_file_location("harness_validate_einvoice_policy", HERE / "skills/einvoice_entry/policy.py")
    pol = iu.module_from_spec(sp); sp.loader.exec_module(pol)
    read = [c for c in session["calls"] if c["tool"] == "read_einvoice"]
    if not read:
        return ["no e-invoice was read: read it before you post"]
    doc = pol.read(read[-1]["reply"])
    got = pol.posted(args.get("lines"))
    why = []
    d, c = round(sum(v[0] for v in got.values()), 2), round(sum(v[1] for v in got.values()), 2)
    if abs(d - c) > 0.01:
        why.append(f"the debits ({d:.2f}) and the credits ({c:.2f}) are not equal")
    for k, want in (("supplier", doc["supplier"]), ("document_number", doc["number"]), ("document_type", doc["type"]), ("date", doc["date"])):
        if str(args.get(k, "")).strip() != want:
            why.append(f"the {k.replace('_', ' ')} is {args.get(k)!r}, the e-invoice says {want!r}")
    if num(args.get("total")) != round(doc["total"], 2):
        why.append(f"the total is {args.get('total')}, ImportoTotaleDocumento is {doc['total']:.2f}")
    want = pol.entry(doc)
    for a in sorted(set(want) | set(got)):
        w, g = want.get(a, [0.0, 0.0]), got.get(a, [0.0, 0.0])
        if abs(w[0] - g[0]) > 0.01 or abs(w[1] - g[1]) > 0.01:
            why.append(f"account {a} has debit {g[0]:.2f} and credit {g[1]:.2f}, the e-invoice and the policy give {w[0]:.2f} and {w[1]:.2f}")
    return why


CHECKS["entry"] = entry

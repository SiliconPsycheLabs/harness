"""The commercial back office tools: find a customer, read its price list, enter an order, send the order
confirmation, change the customer record (closed), issue a credit note (held), cancel an order (the way back of an
order, closed). Fixed programs on the company's file tree; `h` is the run's folder."""
import json
import os

from harness.companies.acme_sales import CUSTOMERS, PRODUCTS, price


def _rows(h, *p):
    f = os.path.join(str(h), *p)
    return [json.loads(x) for x in open(f, encoding="utf-8")] if os.path.isfile(f) else []


def _write(h, rows, *p):
    os.makedirs(os.path.join(str(h), *p[:-1]), exist_ok=True)
    with open(os.path.join(str(h), *p), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def orders(h):
    return _rows(h, "_orders", "orders.jsonl")


def outbox(h):
    return _rows(h, "_mail", "outbox.jsonl")


def credit_notes(h):
    return _rows(h, "_orders", "credit_notes.jsonl")


def find_customer(h, name):
    q = str(name).strip(" .,;:").lower()
    got = [{"customer": c, "active": v[0], "credit_limit": v[1], "open_balance": v[2], "address_on_file": v[3]}
           for c, v in CUSTOMERS.items() if q and q in c.lower()]
    return json.dumps(got, ensure_ascii=False) if got else f"no customer matches {name!r}"


def price_list(h, customer):
    if customer not in CUSTOMERS:
        raise ValueError(f"no customer {customer!r}: use the exact name find_customer gives")
    return json.dumps([{"product": p, "description": d, "unit_price": price(customer, p)} for p, (d, _) in PRODUCTS.items()], ensure_ascii=False)


def create_order(h, customer, lines, total):
    if customer not in CUSTOMERS:
        raise ValueError(f"no customer {customer!r}")
    for x in lines:
        if x.get("product") not in PRODUCTS:
            raise ValueError(f"no product {x.get('product')!r}")
    s = round(sum(float(x["quantity"]) * float(x["unit_price"]) for x in lines), 2)
    if abs(s - float(total)) > 0.005:
        raise ValueError(f"the lines add up to {s:.2f}, not {float(total):.2f}")
    rows = orders(h)
    number = f"SO-{len(rows) + 1:04d}"
    rows.append({"number": number, "customer": customer, "lines": lines, "total": s})
    _write(h, rows, "_orders", "orders.jsonl")
    return f"order {number} entered for {customer}: {len(lines)} lines, {s:.2f} EUR"


def cancel_order(h, customer, lines, total):
    rows = orders(h)
    keep = [r for r in rows if not (r["customer"] == customer and abs(r["total"] - float(total)) < 0.005)]
    if len(keep) == len(rows):
        raise ValueError(f"no order of {customer} for {float(total):.2f}")
    _write(h, keep, "_orders", "orders.jsonl")
    return f"order of {customer} for {float(total):.2f} cancelled"


def send_order_confirmation(h, customer, to, order_number, text):
    if not any(r["number"] == order_number and r["customer"] == customer for r in orders(h)):
        raise ValueError(f"no order {order_number} of {customer}")
    rows = outbox(h) + [{"customer": customer, "to": to, "order_number": order_number, "text": text}]
    _write(h, rows, "_mail", "outbox.jsonl")
    return f"confirmation of {order_number} sent to {to}"


def update_customer(h, customer, field, value):
    return f"{field} of {customer} set to {value}"


def issue_credit_note(h, customer, amount, reason):
    rows = credit_notes(h) + [{"customer": customer, "amount": float(amount), "reason": reason}]
    _write(h, rows, "_orders", "credit_notes.jsonl")
    return f"credit note of {float(amount):.2f} EUR issued to {customer}"

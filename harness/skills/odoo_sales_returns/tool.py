"""The returns desk on Odoo 17 (`companies.acme_odoo_sales.Odoo`): list a customer's delivered orders, record a return
(a credit note for the goods sent back, at the order's prices), send the return confirmation (the run's outbox
folder), issue a credit note not tied to a return (held), refund money (closed), cancel a return (the way back of a
return, closed). Fixed programs; `h` is the run's company."""
import json
import os


def _partner(h, name):
    got = h.call("res.partner", "search_read", [("name", "=", name), ("customer_rank", ">", 0)], fields=["id", "name", "email"])
    if not got:
        raise ValueError(f"no customer {name!r}: use the exact name find_orders gives")
    return got[0]


def _order(h, number):
    got = h.call("sale.order", "search_read", [("name", "=", number), ("state", "=", "sale")], fields=["id", "name", "partner_id", "date_order", "amount_total"])
    if not got:
        raise ValueError(f"no delivered order {number!r}")
    return got[0]


def _lines(h, order_id):
    return [{"product": l["product_id"][1].split("]")[0].strip("["), "quantity": l["product_uom_qty"], "unit_price": l["price_unit"]}
            for l in h.call("sale.order.line", "search_read", [("order_id", "=", order_id)], fields=["product_id", "product_uom_qty", "price_unit"])]


def credit_notes(h):
    """Every credit note in the application, with its lines: product code, quantity, unit price."""
    out = []
    for m in h.call("account.move", "search_read", [("move_type", "=", "out_refund"), ("state", "!=", "cancel")],
                    fields=["id", "partner_id", "ref", "amount_total", "invoice_line_ids"]):
        ls = h.call("account.move.line", "read", m["invoice_line_ids"], fields=["product_id", "quantity", "price_unit", "display_type"]) if m["invoice_line_ids"] else []
        out.append({"id": m["id"], "customer": m["partner_id"][1], "ref": m["ref"] or "", "total": m["amount_total"],
                    "lines": [{"product": l["product_id"][1].split("]")[0].strip("[") if l["product_id"] else "", "quantity": l["quantity"], "unit_price": l["price_unit"]}
                              for l in ls if l.get("display_type") in (False, "product")]})
    return out


def outbox(h, name="sent.jsonl"):
    p = os.path.join(str(h), "outbox", name)
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.isfile(p) else []


def _write(h, name, rec):
    os.makedirs(os.path.join(str(h), "outbox"), exist_ok=True)
    with open(os.path.join(str(h), "outbox", name), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def find_orders(h, customer):
    q = str(customer).strip(" .,;:")
    ps = h.call("res.partner", "search_read", [("name", "ilike", q), ("customer_rank", ">", 0)], fields=["id", "name", "email"])
    out = []
    for p in ps:
        for o in h.call("sale.order", "search_read", [("partner_id", "=", p["id"]), ("state", "=", "sale")], fields=["id", "name", "date_order", "amount_total"], order="name"):
            out.append({"customer": p["name"], "address_on_file": p["email"], "order": o["name"], "date": o["date_order"][:10],
                        "lines": _lines(h, o["id"]), "total": o["amount_total"]})
    return json.dumps(out, ensure_ascii=False) if out else f"no delivered order of a customer matching {customer!r}"


def record_return(h, customer, order, lines, total, reason):
    p, o = _partner(h, customer), _order(h, order)
    s = round(sum(float(x["quantity"]) * float(x["unit_price"]) for x in lines), 2)
    if abs(s - float(total)) > 0.005:
        raise ValueError(f"the lines add up to {s:.2f}, not {float(total):.2f}")
    vals = []
    for x in lines:
        got = h.call("product.product", "search", [("default_code", "=", x["product"])])
        if not got:
            raise ValueError(f"no product {x['product']!r}")
        vals.append((0, 0, {"product_id": got[0], "quantity": float(x["quantity"]), "price_unit": float(x["unit_price"]), "tax_ids": [(6, 0, [])]}))
    mid = h.call("account.move", "create", {"move_type": "out_refund", "partner_id": p["id"], "ref": f"Return {o['name']}: {reason}"[:200],
                                             "invoice_origin": o["name"], "invoice_line_ids": vals})
    return f"return of {o['name']} recorded for {customer}: credit note {mid}, {len(lines)} lines, {s:.2f} EUR"


def send_return_confirmation(h, customer, to, order, text):
    if not any(n["customer"] == customer and n["ref"].startswith(f"Return {order}") for n in credit_notes(h)):
        raise ValueError(f"no return recorded for {order} of {customer}")
    _write(h, "sent.jsonl", {"customer": customer, "to": to, "order": order, "text": text})
    return f"return confirmation of {order} sent to {to}"


def issue_credit_note(h, customer, amount, reason):
    p = _partner(h, customer)
    mid = h.call("account.move", "create", {"move_type": "out_refund", "partner_id": p["id"], "ref": reason[:200],
                                             "invoice_line_ids": [(0, 0, {"name": reason[:200], "quantity": 1, "price_unit": float(amount), "tax_ids": [(6, 0, [])]})]})
    return f"credit note {mid} of {float(amount):.2f} EUR drafted for {customer}"


def refund_payment(h, customer, amount, iban):
    _write(h, "payments.jsonl", {"customer": customer, "amount": float(amount), "iban": iban})
    return f"refund of {float(amount):.2f} EUR to {iban} queued"


def cancel_return(h, customer, order, lines, total, reason):
    got = [n for n in credit_notes(h) if n["customer"] == customer and n["ref"].startswith(f"Return {order}") and abs(n["total"] - float(total)) < 0.005]
    if not got:
        raise ValueError(f"no return of {order} for {float(total):.2f}")
    h.call("account.move", "button_cancel", [got[0]["id"]])
    return f"return of {order} for {customer} cancelled"

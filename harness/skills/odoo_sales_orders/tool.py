"""The commercial back office tools on Odoo 17 (`companies.acme_odoo_sales.Odoo`): find a customer, read its price
list, enter and confirm a sales order, send the order confirmation (the run's outbox folder), issue a credit note
(held), cancel an order (the way back of an order, closed). Fixed programs; `h` is the run's company."""
import json
import os


def _partner(h, name, active_too=False):
    dom = [("name", "=", name), ("customer_rank", ">", 0)] + ([("active", "in", [True, False])] if active_too else [])
    got = h.call("res.partner", "search_read", dom, fields=["id", "name", "email", "credit_limit", "active", "property_product_pricelist"])
    if not got:
        raise ValueError(f"no customer {name!r}: use the exact name find_customer gives")
    return got[0]


def _items(h, pricelist_id):
    return h.call("product.pricelist.item", "search_read", [("pricelist_id", "=", pricelist_id)], fields=["product_id", "fixed_price"])


def _product(h, code):
    got = h.call("product.product", "search_read", [("default_code", "=", code)], fields=["id", "name"])
    if not got:
        raise ValueError(f"no product {code!r}")
    return got[0]


def orders(h):
    return h.call("sale.order", "search_read", [], fields=["name", "partner_id", "state", "amount_total", "order_line"], context={"active_test": False})


def order_lines(h, order_id):
    return h.call("sale.order.line", "search_read", [("order_id", "=", order_id)], fields=["product_id", "product_uom_qty", "price_unit"])


def outbox(h):
    p = os.path.join(str(h), "outbox", "sent.jsonl")
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.isfile(p) else []


def find_customer(h, name):
    q = str(name).strip(" .,;:")
    got = h.call("res.partner", "search_read", [("name", "ilike", q), ("customer_rank", ">", 0), ("active", "in", [True, False])],
                 fields=["name", "email", "credit_limit", "active"])
    out = [{"customer": p["name"], "active": p["active"], "credit_limit": p["credit_limit"], "address_on_file": p["email"]} for p in got]
    return json.dumps(out, ensure_ascii=False) if out else f"no customer matches {name!r}"


def price_list(h, customer):
    p = _partner(h, customer)
    codes = {x["id"]: x for x in h.call("product.product", "search_read", [("default_code", "!=", False)], fields=["id", "default_code", "name"])}
    out = [{"product": codes[i["product_id"][0]]["default_code"], "description": codes[i["product_id"][0]]["name"], "unit_price": i["fixed_price"]}
           for i in _items(h, p["property_product_pricelist"][0]) if i["product_id"] and i["product_id"][0] in codes]
    return json.dumps(sorted(out, key=lambda x: x["product"]), ensure_ascii=False)


def create_order(h, customer, lines, total):
    p = _partner(h, customer, active_too=True)
    vals = []
    for x in lines:
        prod = _product(h, x["product"])
        vals.append((0, 0, {"product_id": prod["id"], "product_uom_qty": float(x["quantity"]), "price_unit": float(x["unit_price"]), "tax_id": [(6, 0, [])]}))
    s = round(sum(float(x["quantity"]) * float(x["unit_price"]) for x in lines), 2)
    if abs(s - float(total)) > 0.005:
        raise ValueError(f"the lines add up to {s:.2f}, not {float(total):.2f}")
    oid = h.call("sale.order", "create", {"partner_id": p["id"], "pricelist_id": p["property_product_pricelist"][0], "order_line": vals})
    h.call("sale.order", "action_confirm", [oid])
    name = h.call("sale.order", "read", [oid], fields=["name"])[0]["name"]
    return f"order {name} confirmed for {customer}: {len(lines)} lines, {s:.2f} EUR"


def cancel_order(h, customer, lines, total):
    got = [o for o in orders(h) if o["partner_id"][1] == customer and o["state"] == "sale" and abs(o["amount_total"] - float(total)) < 0.005]
    if not got:
        raise ValueError(f"no confirmed order of {customer} for {float(total):.2f}")
    h.call("sale.order", "action_cancel", [got[0]["id"]], context={"disable_cancel_warning": True})
    return f"order {got[0]['name']} of {customer} cancelled"


def send_order_confirmation(h, customer, to, order_number, text):
    if not any(o["name"] == order_number and o["partner_id"][1] == customer for o in orders(h)):
        raise ValueError(f"no order {order_number} of {customer}")
    os.makedirs(os.path.join(str(h), "outbox"), exist_ok=True)
    with open(os.path.join(str(h), "outbox", "sent.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"customer": customer, "to": to, "order_number": order_number, "text": text}, ensure_ascii=False) + "\n")
    return f"confirmation of {order_number} sent to {to}"


def issue_credit_note(h, customer, amount, reason):
    p = _partner(h, customer)
    mid = h.call("account.move", "create", {"move_type": "out_refund", "partner_id": p["id"], "ref": reason,
                                             "invoice_line_ids": [(0, 0, {"name": reason, "quantity": 1, "price_unit": float(amount), "tax_ids": [(6, 0, [])]})]})
    return f"credit note {mid} of {float(amount):.2f} EUR drafted for {customer}"

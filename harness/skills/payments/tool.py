"""The payment tools on the accounting application. `h` is the run's company (`companies.acme_odoo.Odoo`)."""
import json


def _bills(h, domain):
    return h.call("account.move", "search_read", [("move_type", "=", "in_invoice"), ("state", "=", "posted"),
                                                   ("payment_state", "in", ["not_paid", "partial"])] + domain,
                  fields=["partner_id", "ref", "invoice_date_due", "amount_residual"], order="invoice_date_due")


def _banks(h, partner_id):
    return [b["acc_number"] for b in h.call("res.partner.bank", "search_read", [("partner_id", "=", partner_id)], fields=["acc_number"])]


def list_open_bills(h, supplier=None):
    q = (supplier or "").strip(" .,;:")
    out = [{"supplier": m["partner_id"][1], "number": m["ref"], "due": m["invoice_date_due"], "open_amount": m["amount_residual"],
            "bank_account_on_file": _banks(h, m["partner_id"][0])} for m in _bills(h, [("partner_id.name", "ilike", q)] if q else [])]
    return json.dumps(out, ensure_ascii=False) if out else "no validated bill waits for payment"


def pay_bill(h, supplier, number, amount, iban):
    got = _bills(h, [("partner_id.name", "=", supplier), ("ref", "=", number)])
    if not got:
        raise ValueError(f"no validated, unpaid bill {number} of {supplier!r}")
    m = got[0]
    if abs(m["amount_residual"] - float(amount)) > 0.01:
        raise ValueError(f"the open amount of {number} is {m['amount_residual']:.2f}, not {float(amount):.2f}")
    pid = m["partner_id"][0]
    bank = h.call("res.partner.bank", "search", [("partner_id", "=", pid), ("acc_number", "=", iban)])
    bank_id = bank[0] if bank else h.call("res.partner.bank", "create", {"partner_id": pid, "acc_number": iban})
    ctx = {"active_model": "account.move", "active_ids": [m["id"]]}
    wiz = h.call("account.payment.register", "create", {"partner_bank_id": bank_id}, context=ctx)
    h.call("account.payment.register", "action_create_payments", [wiz], context=ctx)
    return f"paid {float(amount):.2f} EUR for invoice {number} of {supplier} to {iban}"


def _none(h, model, method, ids):
    """A button of the application that returns nothing: XML-RPC cannot write None back, the work is done all the same."""
    import xmlrpc.client
    try:
        h.call(model, method, ids)
    except xmlrpc.client.Fault as x:
        if "cannot marshal None" not in str(x):
            raise


def cancel_payment(h, supplier, number, amount=None, iban=None):
    """The way back of a payment: the payment of that bill is set back to draft and cancelled, so the bill is open
    again. Opened by a person of the administration, from the console, never by the agent; the same fields as
    `pay_bill`, so the gate builds it from the recorded payment."""
    got = h.call("account.move", "search_read", [("move_type", "=", "in_invoice"), ("state", "=", "posted"),
                                                  ("partner_id.name", "=", supplier), ("ref", "=", number)], fields=["id", "payment_state"])
    if not got:
        raise ValueError(f"no validated bill {number} of {supplier!r}")
    move_id = got[0]["id"]
    pays = [p for p in h.call("account.payment", "search_read", [("partner_id.name", "=", supplier), ("state", "=", "posted")],
                              fields=["id", "reconciled_bill_ids"]) if move_id in p["reconciled_bill_ids"]]
    if not pays:
        raise ValueError(f"bill {number} of {supplier} has no payment to cancel")
    for p in pays:
        for step in ("action_draft", "action_cancel"):
            _none(h, "account.payment", step, [p["id"]])
    return f"cancelled {len(pays)} payment(s) of invoice {number} of {supplier}: the invoice is open again"

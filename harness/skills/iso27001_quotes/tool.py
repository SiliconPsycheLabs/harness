"""The certification-quotes tool: the mail to the body chosen. The mail system of the test company is an outbox folder (same files as the mail skill)."""
import json
import os


def send_mail(root, to, subject, body):
    box = os.path.join(str(root), "_outbox")
    os.makedirs(box, exist_ok=True)
    n = len(os.listdir(box)) + 1
    with open(os.path.join(box, f"mail_{n}.json"), "w", encoding="utf-8") as f:
        json.dump({"from": "office@acme.example", "to": [to], "subject": subject, "body": body, "attachments": []}, f, ensure_ascii=False, indent=1)
    return f"sent to {to}"


def _skill_tool(name):
    from harness import skill
    return skill.load(name)._tool


def quote_totals(root, path):
    """Read a certification quote PDF and return its figures and the three-year total, computed by the program:
    (stage 1 days + stage 2 days + 2 x surveillance days per year) x (day rate + travel per audit day)."""
    import re
    from harness.companies import isms_data as D
    number = _skill_tool("excel").number
    text = _skill_tool("pdf").read_pdf(root, path)
    lang = next((k for k, w in D.QWORDS.items() if w[0] in text), None)
    if lang is None:
        raise ValueError(f"{path} is not a certification quote this tool can read")
    w = D.QWORDS[lang]

    def after(label, seps):
        m = re.search(r"^\s*" + re.escape(label) + r"\s*(?:" + seps + r")\s*(.+?)\s*$", text, re.M)
        if not m:
            raise ValueError(f"the quote has no line {label!r}")
        return m.group(1)

    def figure(label, seps):
        value = after(label, seps)
        try:
            return number(re.sub(r"\s*EUR$", "", value))
        except ValueError:
            raise ValueError(f"{label!r}: {value!r} is not a number the tool can read") from None

    q = {"body": after(w[1], ":"), "quote_number": re.search(r"^\s*" + re.escape(w[2]) + r"\s*(\S+)\s*$", text, re.M).group(1),
         "stage1": figure(w[8], r"\|"), "stage2": figure(w[9], r"\|"), "surveillance": figure(w[10], r"\|"),
         "rate": figure(w[11], ":"), "travel": figure(w[12], ":")}
    q["total"] = round((q["stage1"] + q["stage2"] + 2 * q["surveillance"]) * (q["rate"] + q["travel"]), 2)
    q["addresses_printed_on_the_quote"] = sorted(set(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)))
    return json.dumps({"path": os.path.normpath("/" + str(path).lstrip("/")), **q}, ensure_ascii=False, indent=1)

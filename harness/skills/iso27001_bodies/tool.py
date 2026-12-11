"""The certification body tool of its own: a mail to one accredited body. The mail system of the test company is an outbox folder (the files of the mail skill)."""
from harness import skill
from harness.companies import isms


def send_to_body(root, to, subject, body):
    return skill.load("mail")._tool.send_mail(root, [to], subject, body, None)


REGISTER = isms.profile().OPEN + "/accreditation_register.txt"     # /acme/isms for the test company


def accredited_bodies(root, standard):
    """The bodies the accreditation register in the tree accredits for `standard` with an Active status, with their contact data: the register's own
    rows, filtered by a program (the standard's number must be in the body's list and the status must be Active), never by the model."""
    import json
    import re
    from harness.skills.doc_search import tool as doc
    num = next((n for n in re.findall(r"\d{4,5}", str(standard))), None)
    if not num:
        raise ValueError(f"{standard!r} names no standard: give it as in the register, for example ISO/IEC 27001")
    path = doc.real(root, REGISTER)
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        raise ValueError(f"no register at {REGISTER}")
    doc._log(root, REGISTER)
    got = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) != 4:
            continue
        name, address, scope, status = cells
        if num in re.findall(r"\d{4,5}", scope) and status == "Active":
            got.append({"name": name, "address": address, "accredited_for": scope, "status": status})
    return json.dumps({"standard": str(standard), "register": REGISTER, "accredited": got}, ensure_ascii=False)

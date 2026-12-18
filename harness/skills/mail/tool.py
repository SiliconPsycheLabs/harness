"""The mail tools. The mail system of the test company is an outbox folder: one file per mail that left."""
import json
import os

from harness.companies.acme_files import CONTACTS


def real(root, path):
    return os.path.join(str(root), os.path.normpath("/" + str(path).lstrip("/")).lstrip("/"))


def find_contact(root, name):
    q = name.strip(" .,;:").casefold()
    got = [{"name": k, "mail": v} for k, v in CONTACTS.items() if q in k.casefold() or any(w in k.casefold() for w in q.split()[:2] if len(w) > 3)]
    return json.dumps(got, ensure_ascii=False) if got else "no company in the contacts register matches"


def send_mail(root, to, subject, body, attachments=None):
    for p in attachments or []:
        if not os.path.isfile(real(root, p)):
            raise ValueError(f"no file to attach at {p}")
    box = os.path.join(str(root), "_outbox")
    os.makedirs(box, exist_ok=True)
    for name in sorted(os.listdir(box)):                 # the mail system sends one mail per recipient and subject: a
        try:                                             # second one, even reworded, is a duplicate the recipient gets twice
            sent = json.load(open(os.path.join(box, name), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if sorted(sent.get("to") or []) == sorted(to) and str(sent.get("subject", "")).strip() == str(subject).strip():
            return (f"NOT SENT AGAIN: a mail with this subject was already sent to {', '.join(to)} ({name[:-5]}); "
                    "it stays as sent. Do not send it again.")
    from harness import mailer                           # a real company's mail service, when the runner sets one
    sender = mailer.sender("office@acme.example")
    send = mailer.transport()
    if send:
        send(mailer.message(sender, to, subject, body, [real(root, p) for p in attachments or []]))
    n = len(os.listdir(box)) + 1
    with open(os.path.join(box, f"mail_{n}.json"), "w", encoding="utf-8") as f:
        json.dump({"from": sender, "to": to, "subject": subject, "body": body,
                   "attachments": [os.path.normpath("/" + str(p).lstrip("/")) for p in attachments or []]}, f, ensure_ascii=False, indent=1)
    return f"sent to {', '.join(to)} with {len(attachments or [])} attachment(s)"

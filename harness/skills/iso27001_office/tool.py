"""The ISMS office tool of its own: the invitation to colleagues. The mail system of the test company is an outbox folder (the files of the mail skill)."""
from harness import skill


def send_invitation(root, to, subject, body, attachments=None):
    return skill.load("mail")._tool.send_mail(root, to, subject, body, attachments)

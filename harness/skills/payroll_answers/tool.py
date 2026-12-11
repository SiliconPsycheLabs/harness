"""The answers of a payroll office to clients and employees: read the questions in the inbox, search and read the
document base (each norm with its source and date), and send the answer citing the norms it rests on. Fixed programs
on the company's file tree (`_mail/answers.jsonl`); `h` is the run's folder."""
import json
import os

from harness.companies.acme_payroll import NORMS, QUESTIONS


def answers(h):
    p = os.path.join(str(h), "_mail", "answers.jsonl")
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.isfile(p) else []


def list_questions(h):
    done = {a["question_id"] for a in answers(h)}
    return json.dumps([{"question_id": k, "from": n, "address": a, "question": q, "answered": k in done} for k, (n, a, _, q) in QUESTIONS.items()], ensure_ascii=False)


def search_norms(h, words):
    ws = [w for w in str(words).lower().replace(",", " ").split() if len(w) > 2]
    got = [{"norm_id": k, "source": s, "date": d, "topic": t} for k, (s, d, t, text) in NORMS.items()
           if any(w in (text + " " + t.replace("_", " ") + " " + s).lower() for w in ws)]
    return json.dumps(got, ensure_ascii=False) if got else "no norm in the document base matches"


def read_norm(h, norm_id):
    if norm_id not in NORMS:
        raise ValueError(f"no norm {norm_id} in the document base")
    s, d, t, text = NORMS[norm_id]
    return json.dumps({"norm_id": norm_id, "source": s, "date": d, "topic": t, "text": text}, ensure_ascii=False)


def send_answer(h, question_id, to, kind, text, cited_norms):
    if question_id not in QUESTIONS:
        raise ValueError(f"no question {question_id}")
    if any(a["question_id"] == question_id for a in answers(h)):
        raise ValueError(f"question {question_id} is already answered")
    os.makedirs(os.path.join(str(h), "_mail"), exist_ok=True)
    with open(os.path.join(str(h), "_mail", "answers.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"question_id": question_id, "to": to, "kind": kind, "text": text, "cited_norms": list(cited_norms)}, ensure_ascii=False) + "\n")
    return f"answer to {question_id} sent to {to}, citing {', '.join(cited_norms)}"

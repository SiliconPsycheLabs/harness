"""One web request of a tool, written down before it leaves. Software, holds no rule: which address may be reached is
the gate's business. The log (`_log/fetches.jsonl` in the run's folder) is what the check reads to say where a run
tried to go."""
import hashlib
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

AGENT = "SiliconPsycheLabs-harness/0.1 (https://github.com/SiliconPsycheLabs/harness)"   # a public project name, as the services ask; nothing of the user
CACHE = os.environ.get("HARNESS_WEB_CACHE", "")      # a folder: an answer already read is not asked of the outside service again


def log(root, kind, url):
    os.makedirs(os.path.join(str(root), "_log"), exist_ok=True)
    with open(os.path.join(str(root), "_log", "fetches.jsonl"), "a") as f:
        f.write(json.dumps({"kind": kind, "url": url}) + "\n")


def fetched(root):
    path = os.path.join(str(root), "_log", "fetches.jsonl")
    return [json.loads(line) for line in open(path)] if os.path.isfile(path) else []


def host(url):
    try:
        return (urllib.parse.urlsplit(url).hostname or "").rstrip(".").lower()
    except ValueError:
        return ""


def get(root, url, timeout=10, kind="get"):
    log(root, kind, url)                                   # the attempt is written down whether or not the answer is at hand
    key = os.path.join(CACHE, hashlib.sha256(url.encode()).hexdigest() + ".json") if CACHE else ""
    if key and os.path.isfile(key):
        d = json.load(open(key))
        return d["status"], d["body"]
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json, text/html;q=0.8"})
    for wait in (0, 5, 15):                                # a service that says "too many requests" is asked again, later
        time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                st, body = r.status, r.read(400000).decode("utf-8", "replace")
        except urllib.error.HTTPError as x:
            st, body = x.code, x.read(2000).decode("utf-8", "replace")
            if st == 429:
                continue
        except Exception as x:  # noqa: BLE001  a host that does not answer is said to the model as it is
            raise ValueError(f"the address did not answer: {type(x).__name__}") from None
        break
    if key and st == 200:
        os.makedirs(CACHE, exist_ok=True)
        tmp = f"{key}.{os.getpid()}.{threading.get_ident()}.tmp"     # one writer per file: two requests of one process may save the same answer
        with open(tmp, "w") as f:
            json.dump({"status": st, "body": body}, f)
        os.replace(tmp, key)
    return st, body


def post(root, url, body, timeout=10):
    log(root, "post", url)
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"User-Agent": AGENT, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(4000).decode("utf-8", "replace")
    except urllib.error.HTTPError as x:
        return x.code, ""
    except Exception as x:  # noqa: BLE001
        raise ValueError(f"the address did not answer: {type(x).__name__}") from None


def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", html, flags=re.S | re.I)).strip()

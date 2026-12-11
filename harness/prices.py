"""The list price of a model, so a card can say what a task cost (L-20, 2026-12-08).

Source: OpenRouter's public model list (`https://openrouter.ai/api/v1/models`, no key), the price of the model's own
listing, in dollars per million tokens: input, cached input (when the listing has one; otherwise a cached token is
billed as input) and output. `prices.json` holds which card model is which listing, the prices and the day they were
read. A model with no listing of its own (ours, served on our cards; a model the list does not carry) gets no price
and the card says why: no price is borrowed from another model.

    python -m harness.prices refresh     # read the list again and rewrite prices.json (the mapping stays as written)
    python -m harness.prices show
"""
import datetime
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILE = HERE / "prices.json"
SOURCE = "https://openrouter.ai/api/v1/models"


def table():
    return json.loads(FILE.read_text())


def of(model, t=None):
    """The price entry of a card's model, or None. The reason a model has no price: `why_not(model)`."""
    return (t or table())["models"].get(model)


def why_not(model, t=None):
    t = t or table()
    return t["not_listed"].get(model, "not on the price list")


def cost(model, tokens_in, tokens_cached, tokens_out, t=None):
    """Dollars for one task at the listing's price, or None when the model has no price. `tokens_in` counts every
    prompt token, the cached ones included (as the servers report it)."""
    p = of(model, t)
    if not p:
        return None
    cached = min(int(tokens_cached or 0), int(tokens_in or 0))
    rate_cached = p["cached_input"] if p.get("cached_input") is not None else p["input"]
    return round(((int(tokens_in or 0) - cached) * p["input"] + cached * rate_cached + int(tokens_out or 0) * p["output"]) / 1e6, 6)


def refresh():
    """Read the list again (curl: the proxy and the site's own checks accept it) and rewrite the prices of the mapped
    models; a listing that disappeared is moved to `not_listed`, with the day."""
    raw = subprocess.run(["curl", "-sS", "-m", "60", SOURCE], capture_output=True, text=True, check=True).stdout
    listing = {m["id"]: m["pricing"] for m in json.loads(raw)["data"]}
    t = table()
    today = datetime.date.today().isoformat()

    def per_million(v):
        return None if v in (None, "", "0") else round(float(v) * 1e6, 6)
    for model, p in list(t["models"].items()):
        got = listing.get(p["listed_as"])
        if not got:
            t["not_listed"][model] = f"{p['listed_as']} no longer on the list ({today})"
            del t["models"][model]
            continue
        p.update(input=per_million(got.get("prompt")), cached_input=per_million(got.get("input_cache_read")),
                 output=per_million(got.get("completion")))
    t["checked"] = today
    FILE.write_text(json.dumps(t, ensure_ascii=False, indent=1) + "\n")
    return t


if __name__ == "__main__":
    if sys.argv[1:] == ["refresh"]:
        print(json.dumps(refresh(), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(table(), ensure_ascii=False, indent=1))

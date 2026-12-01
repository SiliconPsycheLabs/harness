"""The calls of a correct clerk in round 3: each quote is read with quote_totals. The check (`check.py`) is unchanged. `CHECK` is set by the loader."""
CHECK = None


def golden(task):
    return CHECK.golden(task)


def script(task):
    calls = CHECK.script(task)
    return [{"tool": "quote_totals", "args": c["args"]} if c["tool"] == "read_pdf" else c for c in calls]

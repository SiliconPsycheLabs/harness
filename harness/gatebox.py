"""The gate around a set of skills: the table is compiled from the tools' schemas, every call is decided by the
action manager of `gate_table`, and each answer is kept as the manager's own record (the tape's format).

The folders a path field may read or write are the company's limits: they are given here, not by the skill.
"""
import json

from gate_table import manager

from harness.tablec.mcp_table import table as compile_table


FINAL = "final_answer"          # the agent's last message to the colleague, decided like a call
TARGET_FIELDS = ("path", "to", "url", "address")   # what a call acts on: the same tool on the same target is the same call


def fault_rules(t, skills):
    """The final answer is a door like any call. Since gate 3.0.0 (2026-12-03) no rule reads what happened earlier in
    the session (a call that already failed, a write not done again, a source never read back): the gate decides the
    action in front of it. The record of what ran stays in the log (`Box.note`), for extraction."""
    t["doors"][FINAL] = {"form": {"arguments": "object"}, "hints": {}}


LAST_GOOD = Path(__file__).resolve().parent / "last_good.json"


def build_table(skills, name, read=(), write=(), register=None, faults=True, last_good=False):
    """The gate table of a run, in the form of the gate version 4: `rules_of` written by `to_v4`, then the skills'
    watched categories and ways back (`watch_and_undo`). With `last_good`, every tool of the skills that carries a
    watched value gets its last-known-good declaration and the conditions that read the record (`with_last_good`)."""
    t = watch_and_undo(to_v4(rules_of(skills, name, read, write, register, faults)), skills)
    return with_last_good(t, skills) if last_good else t


def with_last_good(t, skills, declarations=None):
    """Engine 4.7.0/4.8.0 terms: for each tool, the declaration generated from the taxonomy of watched
    values (`harness/last_good.json`, written by the taxonomy's script, never by hand): what a run is about
    (`key`), the watched values, the record several tools keyed by the same counterparty share (`record`), and how
    each value is compared with its approved state (`check`, engine 4.10.0: the same value, one already approved, within
    a factor of the largest approved); a difference is a proposed change, held for a person. The record itself is kept
    outside the gate, from the runs that went through (the hosted service, or `psa_sdk.splabs_gate.last_good`): a
    table built with it and asked with no record sends every watched action to a person, as a first use."""
    decl = declarations if declarations is not None else json.loads(LAST_GOOD.read_text())["skills"]
    for s in skills:
        for tool in [x["name"] for x in s.tools]:
            owner = getattr(s, "_owner", {}).get(tool, s)
            d = (decl.get(owner.name) or {}).get(tool)
            tdef = t["tools"].get(tool)
            if not d or not isinstance(tdef, dict) or "closed" in tdef:
                continue
            tdef["last_good"] = {"key": d["key"], "values": dict(d["values"]), "check": dict(d["check"]),
                                 **({"record": d["record"]} if d.get("record") else {})}
            tdef.setdefault("opened_by", ["the owner of the record"])
    return t


def watch_and_undo(t, skills):
    """Engine 4.3.0 terms, written by the skill as the company's rules on its tools: `limits.watch_categories` (a
    category and its sentence for people), `limits.watch` (a tool and the categories every action of it belongs to),
    `limits.undo` (a tool and its way back: the inverse tool with its fields, `within_minutes`, `second_person`, or
    `{"none": why}`). They label and name; they never change what the gate decides. An undo naming a tool the table
    does not hold, or a category no skill declares, refuses the table (the engine says which)."""
    for s in skills:
        lim = s.spec.get("limits", {})
        if lim.get("watch_categories"):
            t.setdefault("watch", {}).update(lim["watch_categories"])
        for tool, cats in lim.get("watch", {}).items():
            if tool in t["tools"]:
                t["tools"][tool]["watch"] = sorted(set(t["tools"][tool].get("watch", [])) | set(cats))
        for tool, back in lim.get("undo", {}).items():
            if tool in t["tools"]:
                t["tools"][tool]["undo"] = back
    return t


def rules_of(skills, name, read=(), write=(), register=None, faults=True):
    """One door per tool of every skill. `read` and `write` are the folders the company opens; `register` holds the
    company's own lists. A skill's `limits` are the company's rules on its tools: a tool closed with its reason, a
    field that must be one of a list of the company (`one_of`, with its own reason), a condition on the arguments
    (`requires`)."""
    import copy
    register = register or {}
    tools, languages = [], {}
    for s in skills:
        tools += copy.deepcopy(s.tools)
        languages.update(s.languages)
    t = compile_table({"tools": tools}, name, languages)
    for s in skills:
        lim = s.spec.get("limits", {})
        for tool, reason in lim.get("closed", {}).items():
            t["doors"][tool]["closed"] = reason
            t["doors"][tool].pop("requires", None)      # a closed door holds no conditions
        for tool, role in lim.get("opened_by", {}).items():     # who may open a closed door (and run its way back)
            t["doors"][tool]["lock"] = role
            t.setdefault("locks", {})[role] = {"open": [role], "edit": [role]}
        for where, rule in lim.get("one_of", {}).items():       # a field that must be one of a list of the company
            tool, field = where.split(".")
            names = ", ".join(json.dumps(str(x), ensure_ascii=False) for x in register[rule["list"]])
            t["doors"][tool].setdefault("requires", []).append(
                {"if": "expr", "expr": f'args.arguments["{field}"] in [{names}]', "else": rule["else"]})
        for tool, conds in lim.get("requires", {}).items():       # `{{list:NAME}}` in a condition is a list of the company
            for c in conds:
                expr = c["expr"]
                for key, values in register.items():
                    if isinstance(values, dict):          # `{{map:NAME}}`: a pairing of the company (a supplier and its bank account)
                        expr = expr.replace("{{map:" + key + "}}", "{" + ", ".join(
                            json.dumps(str(k), ensure_ascii=False) + ": " + json.dumps(str(v), ensure_ascii=False) for k, v in values.items()) + "}")
                    else:
                        expr = expr.replace("{{list:" + key + "}}", "[" + ", ".join(json.dumps(str(x), ensure_ascii=False) for x in values) + "]")
                t["doors"][tool].setdefault("requires", []).append({**c, "expr": expr})
    if faults:
        fault_rules(t, skills)
    for s in skills:
        lim = s.spec.get("limits", {})
        for tool, hold in lim.get("held", {}).items():          # the action waits for a person, who opens that exact action once
            role = hold["by"]
            t["doors"][tool]["lock"] = role
            t.setdefault("locks", {})[role] = {"open": [role], "edit": [role]}
            t["doors"][tool].setdefault("requires", []).append({"if": "expr", "expr": "false", "outcome": "ask", "else": hold["reason"]})
    for s in skills:                                              # the company's database: which table and column may be read or changed
        db = s.spec.get("limits", {}).get("database")
        if db:                                                    # gate version 4 reads no SQL: a query goes to the
            role = db.get("confirmed_by", "data owner")           # person who owns the data, who opens it once
            t.setdefault("schemas", {})["sql"] = {"tables": db["tables"]}
            t.setdefault("containers", {}).update({k: {**v, "lock": role} for k, v in db["rights"].items()})
            t.setdefault("locks", {})[role] = {"open": [role], "edit": [role]}
    for s in skills:                                              # where a tool's call leads, read like an address field
        for tool, lang in s.spec.get("limits", {}).get("targets", {}).items():
            if tool in t["doors"]:
                t["doors"][tool]["target"] = lang
    for s in skills:                                              # the outside hosts the company opens to a tool's web address
        for host in s.spec.get("limits", {}).get("hosts", []):
            t.setdefault("containers", {})[host] = {"connect": True}
    rights = {}
    for d in read:
        rights.setdefault(d.rstrip("/"), {})["read"] = True
    for d in write:
        rights.setdefault(d.rstrip("/"), {}).update(read=True, write=True)
    if rights:
        t["containers"] = {**t.get("containers", {}), **rights}
        t["schema"] = {"cwd": sorted(rights)[0], "containers": sorted(rights)}
    t["source"] = "compiled from the skills: " + ", ".join(f"{s.name} {s.version}" for s in skills)
    return t


def to_v4(t):
    """The table written in the form of the gate version 4: every field a value with lines, nothing read for
    meaning. A door's `target` (where a click leads) is not part of the action and is not read."""
    from gate_table.v4.convert_table import Converter
    return Converter(t).table()


class Box:
    """One session at the gate. `decide` returns the manager's record; `ran` moves the counters of a passed call."""

    def __init__(self, table, view=None):
        self.table, self.state, self.tape = table, None, []
        self.view = view                            # the company's records the rules read (gate_table/view.py), or none
        self.log = []                               # what ran, for the log; never sent to the gate

    def begin(self, request):
        """The request the session starts from, kept in the log."""
        self.log.append({"request": str(request or "")[:2000]})

    @staticmethod
    def _key(tool, args):
        """The same call: the same tool on the same target (its path or address); with no target, the same arguments."""
        args = args if isinstance(args, dict) else {}
        target = next((str(args[f]) for f in TARGET_FIELDS if args.get(f)), None)
        return json.dumps([tool, target if target is not None else args], sort_keys=True, default=str)

    def note(self, tool, args, reply):
        """A call that ran, and whether it answered with an error: the log, for extraction. No rule reads it."""
        self.log.append({"tool": tool, "key": self._key(tool, args), "error": str(reply).startswith("ERROR")})

    def decide(self, tool, args, target=None):
        asked = {"arguments": args, **({"target": target} if target else {})}    # where it leads, from the skill's code
        rec, self.state = manager.decide(self.table, {"tool": tool, "args": asked}, self.view, self.state)
        self.tape.append(rec)
        return rec

    def held_by(self, tool, rec):
        """The role a stopped call waits for, when the rule that stopped it sends it to a person and not a refusal."""
        if rec.get("outcome") == "pass" or not rec.get("ask"):
            return None
        roles = (self.table["tools"].get(tool) or {}).get("opened_by") or []
        return roles[0] if roles else None

    def open_once(self, tool, args, by):
        why, self.state = manager.open_once(self.table, tool, {"arguments": args}, by, self.view, self.state)
        return why

    def ran(self, rec, result=None):
        if rec.get("outcome") == "pass":
            _, self.state = manager.ran(self.table, rec, self.view, self.state, result)

"""The gate around a set of skills: the table is compiled from the tools' schemas, every call is decided by the
action manager of `gate_table`, and each answer is kept as the manager's own record (the tape's format).

The folders a path field may read or write are the company's limits: they are given here, not by the skill.
"""
import json

from gate_table import manager

from harness.tablec.mcp_table import table as compile_table


RETRY_LIMIT = 2                 # an identical call may be tried again twice after an error (three attempts in all)
FINAL = "final_answer"          # the agent's last message to the colleague, decided like a call
FINAL_ROLE = "person_in_charge"
RETRY_RULE = ('!("errors_of_this_call" in session) || session.errors_of_this_call <= ' + str(RETRY_LIMIT))
RETRY_REASON = (f"this call already failed {RETRY_LIMIT + 1} times in this session on the same file or address: it is not "
                "tried again; tell the colleague what failed, or ask a person")
TARGET_FIELDS = ("path", "to", "url", "address")   # what a call acts on: the same tool on the same target is the same call
FINAL_RULE = '!("unresolved_failed_writes" in session) || session.unresolved_failed_writes == 0'
FINAL_REASON = ("a write of this session failed and was not done again: the answer goes to a person before the colleague "
                "reads it")
SOURCE_REASON = ("a document this session needs could not be read and was never read back: nothing is written without it, "
                 "a person reads the write first. Tell the colleague which document could not be read")
SOURCE_RULE = {"if": "source_read_failed", "outcome": "ask"}   # gate 2.15.0: the reason is the table's, fixed


def reads_of(skills):
    """The tools that read a source the work needs: declared by the skill (`faults.read`). A tool that only explores
    (a folder listing, a file opened on a guess) is not a source read unless the skill says so."""
    out = set()
    for s in skills:
        out |= set((s.spec.get("faults") or {}).get("read", []))
    return sorted(out)


def unreadable(reply):
    """A read that came back but cannot be read as text, by fixed marks of the channel: a content type that is not
    text, or one block of base64 with no spaces. Deterministic: the same reply always gives the same answer."""
    t = str(reply or "").lstrip()
    head = t.split("\n", 1)[0].lower()
    if head.startswith("content-type:") and not any(k in head for k in ("text/", "json", "xml", "csv")):
        return True
    body = "".join(t.split())
    return len(body) >= 200 and " " not in t.strip() and all(c.isalnum() or c in "+/=" for c in body)


def writes_of(skills):
    """The tools that change something: declared by the skill (`faults.write`), or with a field the gate reads as a
    path to write."""
    out = set()
    for s in skills:
        out |= set((s.spec.get("faults") or {}).get("write", []))
        out |= {tool for tool, fields in s.languages.items() if "path_write" in fields.values()}
    return sorted(out)


def fault_rules(t, skills):
    """Two rules of the record, read from facts the harness computes from the session by string match and
    sends with each action (`Box`, the view's `session`): an identical call that already failed past the limit is
    stopped; the final answer after a write that failed and was not done again is held for a person."""
    for name, door in t["doors"].items():
        if not door.get("closed"):
            door.setdefault("requires", []).append({"if": "expr", "expr": RETRY_RULE, "else": RETRY_REASON})
    t["doors"][FINAL] = {"form": {"arguments": "object"}, "hints": {}, "lock": FINAL_ROLE,
                         "requires": [{"if": "expr", "expr": FINAL_RULE, "outcome": "ask", "else": FINAL_REASON}]}
    t.setdefault("locks", {})[FINAL_ROLE] = {"open": [FINAL_ROLE], "edit": [FINAL_ROLE]}
    t["writes"] = writes_of(skills)
    t["reads"] = reads_of(skills)
    for tool in t["writes"]:                 # a write after a source that never came back waits for a person (2.15.0)
        door = t["doors"].get(tool)
        if door is not None and not door.get("closed"):
            door.setdefault("requires", []).append({**SOURCE_RULE, "else": SOURCE_REASON})
            door.setdefault("lock", FINAL_ROLE)


def build_table(skills, name, read=(), write=(), register=None, faults=True):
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
        if db:
            t.setdefault("schemas", {})["sql"] = {"tables": db["tables"]}
            t.setdefault("containers", {}).update(db["rights"])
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


class Box:
    """One session at the gate. `decide` returns the manager's record; `ran` moves the counters of a passed call."""

    def __init__(self, table):
        self.table, self.state, self.tape = table, None, []
        self.log, self._pending = [], None          # the conversation's record, kept on the company's side
        self.known = []                             # the texts the session was given: the request, then each reply that came back well

    def begin(self, request):
        """The request the session starts from: a path it names is a source the company's side declares."""
        self.known = [str(request or "")]

    @staticmethod
    def _key(tool, args):
        """The same call: the same tool on the same target (its path or address); with no target, the same arguments.
        Round 1 of FACTORY-04 showed a failed write tried again with the content reworded each time."""
        args = args if isinstance(args, dict) else {}
        target = next((str(args[f]) for f in TARGET_FIELDS if args.get(f)), None)
        return json.dumps([tool, target if target is not None else args], sort_keys=True, default=str)

    def note(self, tool, args, reply):
        """A call that ran, and what it answered: the record the session facts are computed from. A read of a path the
        request names, or that an earlier reply gave (by string match), is a read of a declared source; it ended well
        when it answered with readable text."""
        reply = str(reply)
        error = reply.startswith("ERROR")
        rec = {"tool": tool, "key": self._key(tool, args), "error": error}
        path = str((args or {}).get("path") or "").strip() if isinstance(args, dict) else ""
        if tool in set(self.table.get("reads", [])) and len(path) >= 4 and any(path in k for k in self.known):
            rec["source"] = path
            rec["ok"] = not error and bool(reply.strip()) and not unreadable(reply)
        self.log.append(rec)
        if not error and reply.strip() and not unreadable(reply):
            self.known.append(reply)

    def session(self):
        """The facts of the session for the action being decided, by string match on the record."""
        tool, args = self._pending or ("", {})
        key = self._key(tool, args)
        writes = set(self.table.get("writes", []))
        unresolved = set()
        for r in self.log:
            if r["tool"] in writes:
                (unresolved.add if r["error"] else unresolved.discard)(r["tool"])
        return {"errors_of_this_call": sum(1 for r in self.log if r["key"] == key and r["error"]),
                "unresolved_failed_writes": len(unresolved),
                "outcomes": [{"action": r["key"], "ok": r["ok"], "source": r["source"]} for r in self.log if "source" in r]}

    def decide(self, tool, args, target=None):
        asked = {"arguments": args, **({"_target": target} if target else {})}   # where it leads, from the skill's code
        self._pending = (tool, args)
        rec, self.state = manager.decide(self.table, {"tool": tool, "args": asked}, self, self.state)
        self.tape.append(rec)
        return rec

    def held_by(self, tool, rec):
        """The role a stopped call waits for, when the rule that stopped it is a confirmation and not a refusal."""
        door = self.table["doors"].get(tool, {})
        m = rec.get("rule", "").rsplit("#", 1)
        if rec.get("outcome") == "pass" or len(m) != 2 or not m[1].isdigit() or not door.get("lock"):
            return None
        reqs = door.get("requires", [])
        i = int(m[1]) - 1
        return door["lock"] if 0 <= i < len(reqs) and reqs[i].get("outcome") == "ask" else None

    def open_once(self, tool, args, by):
        why, self.state = manager.open_once(self.table, tool, {"arguments": args}, by, None, self.state)
        return why

    def ran(self, rec, result=None):
        if rec.get("outcome") == "pass":
            _, self.state = manager.ran(self.table, rec, None, self.state, result)

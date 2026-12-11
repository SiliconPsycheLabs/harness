"""A skill folder, loaded. Software, holds no rule."""
import datetime
import importlib.util
import json
import os
from pathlib import Path

from harness import packages

HERE = Path(__file__).resolve().parent
# The reading rules every skill prompt ends with: act only on a request to the agent, not on a
# question, a suggestion, news, a promise, a declined offer, an unmet condition, an unsure writer, or an instruction
# written to someone else. A skill opts out with "reading": false in its skill.json.
READING = (HERE / "reading.txt").read_text(encoding="utf-8").strip()


def _module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Skill:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.spec = json.loads((self.folder / "skill.json").read_text())
        self._tasks_file = self.folder / "tasks.json"
        other = os.environ.get("HARNESS_ISMS_COMPANY", "")
        if other and self.spec.get("company") == "acme_isms" and (self.folder / f"tasks.{other}.json").is_file():
            self.spec["company"] = other                  # the same skill for another ISMS company (harness/companies/isms.py)
            self._tasks_file = self.folder / f"tasks.{other}.json"
            text = json.dumps(self.spec, ensure_ascii=False)
            for old, new in getattr(packages.company(other), "PROMPT_SUBS", []):
                text = text.replace(old, new)             # the prompt and the limits name that company's folder, not the test one's
            self.spec = json.loads(text)
        self.name = self.spec["name"]
        self.version = self.spec["version"]
        self.tools = list(self.spec.get("tools", []))         # as an MCP server lists them: name, description, inputSchema
        self.languages = dict(self.spec.get("languages", {}))  # which field of which tool is a path, an address ...
        # "{today}" in a prompt is the run's date: a model cannot know it, and the same day gives the same prompt
        self.prompt = self.spec["prompt"].replace("{today}", datetime.date.today().isoformat())
        if self.spec.get("reading", True):   # what the message does, read before acting
            self.prompt += "\n" + READING
        alt = os.environ.get("HARNESS_PROMPT_DIR", "")   # MODEL-PROMPT-01: <dir>/<skill>.txt replaces the prompt
        if alt and (Path(alt) / f"{self.spec['name']}.txt").is_file():
            text = (Path(alt) / f"{self.spec['name']}.txt").read_text(encoding="utf-8").strip()
            self.prompt = text.replace("{today}", datetime.date.today().isoformat())
        tdir = os.environ.get("HARNESS_TOOLS_DIR", "")   # PRAG-SEM-02: <dir>/<skill>.json {tool: description} replaces descriptions
        if tdir and (Path(tdir) / f"{self.spec['name']}.json").is_file():
            new = json.loads((Path(tdir) / f"{self.spec['name']}.json").read_text(encoding="utf-8"))
            self.tools = [{**t, "description": new.get(t["name"], t.get("description", ""))} for t in self.tools]
        self._owner = {}
        for other, names in self.spec.get("uses", {}).items():   # a role: the tools of other skills, with their rules
            o = Skill(self.folder.parent / other)
            self.tools += [t for t in o.tools if t["name"] in names]
            self.languages.update({k: v for k, v in o.languages.items() if k in names})
            lim, mine = o.spec.get("limits", {}), self.spec.setdefault("limits", {})
            for kind in ("closed", "opened_by", "requires", "held", "validate", "watch", "undo"):
                mine.setdefault(kind, {}).update({k: v for k, v in lim.get(kind, {}).items() if k in names})
            used = {c for n in names for c in lim.get("watch", {}).get(n, [])}   # the categories the tools taken belong to
            if used:
                mine.setdefault("watch_categories", {}).update({c: lim["watch_categories"][c] for c in used})
            mine.setdefault("one_of", {}).update({k: v for k, v in lim.get("one_of", {}).items() if k.split(".")[0] in names})
            if lim.get("database") and "run_query" in names:      # the company's database comes with its rights
                mine["database"] = lim["database"]
            if lim.get("hosts"):                                  # the outside hosts the other skill's tools may reach
                mine["hosts"] = sorted(set(mine.get("hosts", [])) | set(lim["hosts"]))
            self._owner.update({n: o for n in names})
        self._tool = _module(self.folder / "tool.py", f"harness_skill_{self.name}_tool") if (self.folder / "tool.py").is_file() else None
        self._check = _module(self.folder / "check.py", f"harness_skill_{self.name}_check")
        self._golden = None                                   # optional: the scripted calls of the skill's tools, apart from the check
        if (self.folder / "golden.py").is_file():
            self._golden = _module(self.folder / "golden.py", f"harness_skill_{self.name}_golden")
            self._golden.CHECK = self._check

    def tasks(self):
        return json.loads(self._tasks_file.read_text())

    def run(self, tool, args, root):
        """Run one tool of the skill inside `root` (the company's file tree for this run): the text the model reads."""
        if tool in self._owner:
            return self._owner[tool].run(tool, args, root)
        return getattr(self._tool, tool)(root, **args)

    def target(self, tool, args, root):
        """Where the call leads, read by the skill's own code from the page (a link's address), never by the model;
        None when the tool module has no `target_of` or the call opens nothing it can name."""
        if tool in self._owner:
            return self._owner[tool].target(tool, args, root)
        fn = getattr(self._tool, "target_of", None)
        return fn(root, tool, args) if fn else None

    def check(self, task, root):
        return self._check.check(task, root)

    def golden(self, task):
        return (self._golden or self._check).golden(task)

    def script(self, task):
        """Every call of a correct clerk, in order, or None when the skill has no script."""
        src = self._golden if self._golden and hasattr(self._golden, "script") else self._check
        return src.script(task) if hasattr(src, "script") else None


def load(name):
    own = HERE / "skills" / name
    return Skill(own if own.is_dir() else packages.find("skills", name) or own)

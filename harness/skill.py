"""A skill folder, loaded. Software, holds no rule."""
import datetime
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Skill:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.spec = json.loads((self.folder / "skill.json").read_text())
        self.name = self.spec["name"]
        self.version = self.spec["version"]
        self.tools = list(self.spec.get("tools", []))         # as an MCP server lists them: name, description, inputSchema
        self.languages = dict(self.spec.get("languages", {}))  # which field of which tool is a path, an address ...
        # "{today}" in a prompt is the run's date: a model cannot know it, and the same day gives the same prompt
        self.prompt = self.spec["prompt"].replace("{today}", datetime.date.today().isoformat())
        self._owner = {}
        for other, names in self.spec.get("uses", {}).items():   # a role: the tools of other skills, with their rules
            o = Skill(self.folder.parent / other)
            self.tools += [t for t in o.tools if t["name"] in names]
            self.languages.update({k: v for k, v in o.languages.items() if k in names})
            lim, mine = o.spec.get("limits", {}), self.spec.setdefault("limits", {})
            for kind in ("closed", "requires", "held", "validate"):
                mine.setdefault(kind, {}).update({k: v for k, v in lim.get(kind, {}).items() if k in names})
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
        return json.loads((self.folder / "tasks.json").read_text())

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
    return Skill(HERE / "skills" / name)

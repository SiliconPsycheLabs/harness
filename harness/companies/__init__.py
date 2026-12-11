"""A company is where a skill does its work: a file tree, or a real application with invented data.

Every company module gives: `READ`, `WRITE` (folders the company opens to path fields), `REGISTER` (the company's own
lists a rule may read, e.g. its suppliers), `build(root, key)` (the company at its start for one run: what the tools
and the check are handed), and `finish(handle, row, task)` (keep the evidence, give the run's resources back).
"""
from harness import packages

# A company in production is never run by an agent (its rule: CLAUDE.md). Its module can still be read for its
# constants (a table is compiled offline, with no call), but every function of it (build, finish, prepare, any
# connection) refuses to run. The names live in `production.py`, which stays in this repository.
try:
    from harness.companies.production import FORBIDDEN
except ImportError:
    FORBIDDEN = ()


class Forbidden(RuntimeError):
    pass


class _Wall:
    def __init__(self, name, mod):
        self._name, self._mod = name, mod

    def __getattr__(self, attr):
        value = getattr(self._mod, attr)
        if callable(value) and not isinstance(value, type):
            def refused(*a, **k):
                raise Forbidden(f"{self._name}.{attr}: a company in production, agents never run on it (CLAUDE.md)")
            return refused
        return value


def load(name):
    mod = packages.company(name)
    return _Wall(name, mod) if str(name).lower().startswith(FORBIDDEN) else mod

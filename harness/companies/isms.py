"""Which company the ISO/IEC 27001 skills work for in this process: `HARNESS_ISMS_COMPANY` names a company module with
the constants of `acme_isms` (the default, the fictional test company). The orchestrator sets it from its company
argument; a skill whose `company` is `acme_isms` then loads `tasks.<company>.json` and builds that company instead.
Software, holds no rule."""
import importlib
import os

DEFAULT = "acme_isms"


def name():
    return os.environ.get("HARNESS_ISMS_COMPANY") or DEFAULT


def profile():
    return importlib.import_module(f"harness.companies.{name()}")


def evidence():
    """The module of the fixed evidence exports and their expected figures: the test company's, or the company's own."""
    p = profile()
    return importlib.import_module(getattr(p, "EVIDENCE_MODULE", "harness.companies.isms_evidence"))

"""Regression tests for bug #5: two migrations shared revision id d4e5f6a7b8c9 (two heads)."""
import os
import warnings

from alembic.config import Config
from alembic.script import ScriptDirectory

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _script_dir():
    cfg = Config(os.path.join(BACKEND, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BACKEND, "alembic"))
    return ScriptDirectory.from_config(cfg)


def test_single_linear_migration_head_without_duplicate_ids():
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # alembic warns "Revision ... is present more than once"
        script = _script_dir()
        heads = script.get_heads()
        revisions = [r.revision for r in script.walk_revisions()]
    assert len(heads) == 1
    assert len(revisions) == len(set(revisions))

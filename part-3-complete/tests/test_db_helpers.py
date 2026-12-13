"""
PHASE 3 tests: verify session_scope() actually commits on success and
actually rolls back on failure - checked by re-querying the database
afterwards, not by inspecting internal state.
"""

import pytest

from backend.utils.db_helpers import session_scope
from backend.models import SystemSetting


def test_session_scope_commits_on_success(db):
    with session_scope() as session:
        session.add(SystemSetting(key="phase3_commit_test", value="1"))

    fetched = SystemSetting.query.filter_by(key="phase3_commit_test").first()
    assert fetched is not None
    assert fetched.value == "1"


def test_session_scope_rolls_back_on_exception(db):
    with pytest.raises(RuntimeError):
        with session_scope() as session:
            session.add(SystemSetting(key="phase3_rollback_test", value="1"))
            raise RuntimeError("simulated failure mid-transaction")

    fetched = SystemSetting.query.filter_by(key="phase3_rollback_test").first()
    assert fetched is None

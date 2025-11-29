import os
import sqlite3
from pathlib import Path
import tempfile
import pytest

from pytune.auth import (
    initialize_database,
    create_user,
    verify_user,
    upgrade_hash_iterations,
    LOCKOUT_THRESHOLD,
)


@pytest.fixture()
def tmp_db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        initialize_database(path)
        yield path
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def test_create_and_verify_user(tmp_db):
    u = create_user(tmp_db, "Alice", "Str0ngPass!")
    assert u.username == "Alice"
    assert verify_user(tmp_db, "Alice", "Str0ngPass!") is True
    assert verify_user(tmp_db, "Alice", "Wrong") is False


def test_lockout_after_failures(tmp_db):
    create_user(tmp_db, "Bob", "PassWord123")
    # Fail enough times to trigger lockout
    for _ in range(LOCKOUT_THRESHOLD):
        assert verify_user(tmp_db, "Bob", "bad") is False
    # Now should remain locked even with correct password
    assert verify_user(tmp_db, "Bob", "PassWord123") is False


def test_upgrade_stub(tmp_db):
    create_user(tmp_db, "Carol", "BetterPass1!")
    count = upgrade_hash_iterations(tmp_db, new_iterations=300_000)
    # We expect at least one account flagged if iterations lower
    assert count >= 1

"""Tests the allowlistapp-check cli used by fail2ban."""

import sys
from typing import TYPE_CHECKING

import pytest

from allowlistapp.check import is_allowed, main
from allowlistapp.services.allowlist import AllowList

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """A database written by the app, one default subnet and one logged in IP."""
    db_path = tmp_path / "database.csv"
    al = AllowList(db_path, ["192.168.0.0/24"], revert_daily=False)
    al.add_to_allowlist("bob", "203.0.113.7")
    return db_path


@pytest.mark.parametrize(
    ("ip", "expected"),
    [
        ("203.0.113.7", True),  # Logged in
        ("192.168.0.55", True),  # Inside a default subnet
        ("198.51.100.1", False),  # Not in the list
        ("not an ip", False),
    ],
)
def test_is_allowed(db_path: Path, ip: str, expected: bool) -> None:
    """TEST: IPs are matched against rows and subnets, invalid IPs aren't allowed."""
    assert is_allowed(db_path, ip) is expected


def test_is_allowed_skips_bad_rows(tmp_path: Path) -> None:
    """TEST: A hand edited bad row doesn't stop later rows matching."""
    db_path = tmp_path / "database.csv"
    db_path.write_text("username,ip,date\nbob,garbage,x\nalice,203.0.113.7,x\n")
    assert is_allowed(db_path, "203.0.113.7")


def test_is_allowed_missing_db(tmp_path: Path) -> None:
    """TEST: No database yet means nothing is allowed."""
    assert not is_allowed(tmp_path / "database.csv", "203.0.113.7")


def test_main_exit_codes(db_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """TEST: Exit 0 when allowed, 1 when not, that's what fail2ban reads."""
    for ip, code in (("203.0.113.7", 0), ("198.51.100.1", 1)):
        monkeypatch.setattr(sys, "argv", ["allowlistapp-check", "--db", str(db_path), ip])
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == code

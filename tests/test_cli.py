"""Check the installed package and its command surface."""

from importlib.metadata import version
import sys

import pytest

from se_leanguish_kit import cli
from se_leanguish_kit._version import __version__

COMMAND = "se-leanguish-kit"


def test_package_version_matches_distribution():
    """Check the generated version against installed metadata."""
    assert __version__ == version(COMMAND)


@pytest.mark.parametrize("option", ["--help", "--version"])
def test_information_options(option, monkeypatch, capsys):
    """Check successful information requests."""
    monkeypatch.setattr(sys, "argv", [COMMAND, option])
    with pytest.raises(SystemExit) as result:
        cli.main()
    assert result.value.code == 0
    out, err = capsys.readouterr()
    assert not err
    if option == "--version":
        assert out.strip() == f"{COMMAND} {version(COMMAND)}"
    else:
        assert COMMAND in out
        assert "English readings" in " ".join(out.split())
        assert "--help" in out
        assert "--version" in out


def test_no_arguments_shows_help(monkeypatch, capsys):
    """Show the same help by default as with an explicit request."""
    monkeypatch.setattr(sys, "argv", [COMMAND])
    cli.main()
    default = capsys.readouterr()
    monkeypatch.setattr(sys, "argv", [COMMAND, "--help"])
    with pytest.raises(SystemExit):
        cli.main()
    assert default == capsys.readouterr()


@pytest.mark.parametrize("argument", ["investigate", "--unknown", "--ver"])
def test_unsupported_argument(argument, monkeypatch, capsys):
    """Reject unsupported arguments and abbreviated options."""
    monkeypatch.setattr(sys, "argv", [COMMAND, argument])
    with pytest.raises(SystemExit) as result:
        cli.main()
    assert result.value.code == 2
    out, err = capsys.readouterr()
    assert not out
    assert argument in err

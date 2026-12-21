"""``scripts/publish.sh`` names the PyPI token's env file by an absolute path, in its header, in the
live command the dry run prints and in its error texts, so the printed command works pasted from
any directory. The owner keeps the file under ``~/.config/typedstandards/``; a relative name
failed when the printed command ran from the checkout.

Each message line is evaluated by bash, as the script prints it, with ``HOME`` set to a temporary
directory; the header's command is read as the shell would read it."""

from __future__ import annotations

import os
import re
import shlex
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "scripts" / "publish.sh"
ENV_FILE = ".config/typedstandards/pypi.env"

#: A say or die call: the name, then its one double-quoted argument.
_MESSAGE = re.compile(r'\b(?:say|die) ("(?:[^"\\]|\\.)*")')


def _printed(argument: str, home: Path) -> str:
    """What bash prints for a double-quoted argument, with HOME set to ``home``."""
    result = subprocess.run(
        ["bash", "-c", f"printf '%s\\n' {argument}"],
        env={"HOME": str(home), "PATH": os.environ["PATH"]},
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def _env_file(command: str, home: Path) -> str:
    """The --env-file value of a command line, as a shell run from any directory would read it."""
    words = shlex.split(command[command.index("op run") :])
    (value,) = [w.removeprefix("--env-file=") for w in words if w.startswith("--env-file=")]
    return value.replace("$HOME", str(home))


def test_every_env_file_the_script_names_is_absolute(tmp_path: Path) -> None:
    named = []
    for number, line in enumerate(SCRIPT.read_text(encoding="utf-8").splitlines(), 1):
        if "--env-file" not in line:
            continue
        if line.lstrip().startswith("#"):
            text = line.lstrip().removeprefix("#")
        else:
            match = _MESSAGE.search(line)
            assert match, f"publish.sh:{number} names --env-file outside a say or die message"
            text = _printed(match.group(1), tmp_path)
        named.append((number, _env_file(text, tmp_path)))
    # The header, the dry run's printed live command, and the live run's two error texts.
    assert len(named) >= 4, named
    wrong = [(n, value) for n, value in named if value != str(tmp_path / ENV_FILE)]
    assert wrong == [], f"not {tmp_path / ENV_FILE}: {wrong}"

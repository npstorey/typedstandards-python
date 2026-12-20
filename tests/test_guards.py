"""Acceptance 2: the wrapper reads no seed, passes its child no environment but the inherited
one, and imports no digest module.

Each rule is checked statically (guards.py scans the package's source) and the first two at run
time as well (the wrapper's child processes and its environment reads are recorded while it
drives the real CLI). Each scanner is also driven over a tree of offending modules, so a guard
that can no longer fail is itself a failure.
"""

from __future__ import annotations

import ast
import os
import subprocess
from collections.abc import Iterator, MutableMapping
from pathlib import Path
from typing import Any

import pytest
from guards import env_overrides, folded_string, hash_imports, seed_references
from support import SEED_VARIABLE, declaration_input, self_certifying_input

import typedstandards

PACKAGE = Path(typedstandards.__file__).parent


# --- statically, over the package -------------------------------------------------------------


def test_package_names_no_seed_variable() -> None:
    assert seed_references(PACKAGE) == []


def test_package_passes_no_environment() -> None:
    assert env_overrides(PACKAGE) == []


def test_package_imports_no_digest_module() -> None:
    assert hash_imports(PACKAGE) == []


def test_only_pin_imports_a_digest_module() -> None:
    """pin.py is allowlisted for its one digest, a signed assertion; no other module joins it."""
    assert {line.split(":", 1)[0] for line in hash_imports(PACKAGE, allow=frozenset())} == {"pin.py"}


def test_package_runs_no_global_cli() -> None:
    """The wrapper runs the vendored entry file, never npx or a typedstandards on PATH."""
    for path in PACKAGE.rglob("*.py"):
        if "_vendor" in path.relative_to(PACKAGE).parts:
            continue
        text = path.read_text(encoding="utf-8")
        assert "npx" not in text, path
        assert 'which("typedstandards")' not in text, path


# --- each scanner fails on offenders ------------------------------------------------------------

OFFENDERS = {
    "reads_seed.py": "import os\nseed = os.environ.get('TYPEDSTANDARDS_SIGNING_SEED_B64')\n",
    "joined_seed.py": "import os\nseed = os.environ['TYPEDSTANDARDS_SIGNING_' 'SEED_B64']\n",
    "comment_seed.py": "# the CLI reads TYPEDSTANDARDS_SIGNING_SEED_B64\n",
    # The name built at run time from literals: no line and no one constant holds it.
    "plus_seed.py": "import os\nseed = os.environ.get('TYPEDSTANDARDS_SIGNING_' + 'SEED_B64')\n",
    "join_seed.py": "import os\nseed = os.environ['_'.join(['TYPEDSTANDARDS', 'SIGNING', 'SEED', 'B64'])]\n",
    "empty_join_seed.py": "import os\nseed = os.environ[''.join(('TYPEDSTANDARDS_SIGNING_', 'SEED_B64'))]\n",
    "fstring_seed.py": "import os\nseed = os.environ[f\"TYPEDSTANDARDS_SIGNING_{'SEED'}_B64\"]\n",
    "env_kw.py": "import subprocess\nsubprocess.run(['node'], env={'A': 'b'})\n",
    "env_star.py": "import subprocess\nsubprocess.run(['node'], **{'env': {}})\n",
    "env_set.py": "import os\nos.environ['X'] = 'y'\n",
    "env_update.py": "import os\nos.environ.update(X='y')\n",
    "env_putenv.py": "import os\nos.putenv('X', 'y')\n",
    "env_execve.py": "import os\nos.execve('/bin/true', ['true'], {})\n",
    "hash_import.py": "import hashlib\n",
    "hash_from.py": "from hashlib import sha256\n",
    "hash_dynamic.py": "import importlib\nh = importlib.import_module('hashlib')\n",
    "hash_hmac.py": "import hmac\n",
    "pin.py": "import hashlib\n",
    # Re-import routes (the cold read's four), each outside the allowlist.
    "reimport_from_pin.py": "from .pin import hashlib\n",
    "pin_attribute.py": "from . import pin\ndigest = pin.hashlib.sha256(b'x')\n",
    "sys_modules.py": "import sys\ndigest = sys.modules['hashlib'].sha256(b'x')\n",
    "dynamic_name.py": "import importlib\nmodule = importlib.import_module('hash' + 'lib')\n",
}


@pytest.fixture
def offenders(tmp_path: Path) -> Path:
    for name, text in OFFENDERS.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def _files(found: list[str]) -> set[str]:
    return {line.split(":", 1)[0] for line in found}


def test_seed_scanner_fails_on_offenders(offenders: Path) -> None:
    assert _files(seed_references(offenders)) == {
        "reads_seed.py",
        "joined_seed.py",
        "comment_seed.py",
        "plus_seed.py",
        "join_seed.py",
        "empty_join_seed.py",
        "fstring_seed.py",
    }


@pytest.mark.parametrize(
    ("source", "value"),
    [
        ("'a' 'b'", "ab"),
        ("('a' + 'b') + f\"{'c'}d{'e'!s}\"", "abcde"),
        ("'-'.join(['a', 'b' + 'c'])", "a-bc"),
        ("('' + '_').join(('a', f'{\"b\"}'))", "a_b"),
        ("name + 'a'", None),
        ("f'{name}a'", None),
        ("f\"{'a'!r}\"", None),
        ("f\"{'a':>3}\"", None),
        ("'_'.join(parts)", None),
        ("'_'.join(['a', name])", None),
        ("'a' * 2", None),
    ],
)
def test_the_seed_scanner_folds_only_expressions_of_literals(source: str, value: str | None) -> None:
    assert folded_string(ast.parse(source, mode="eval").body) == value


def test_env_scanner_fails_on_offenders(offenders: Path) -> None:
    assert _files(env_overrides(offenders)) == {
        "env_kw.py",
        "env_star.py",
        "env_set.py",
        "env_update.py",
        "env_putenv.py",
        "env_execve.py",
    }


def test_hash_scanner_fails_on_offenders_and_allows_only_pin(offenders: Path) -> None:
    assert _files(hash_imports(offenders)) == {
        "hash_import.py",
        "hash_from.py",
        "hash_dynamic.py",
        "hash_hmac.py",
        "reimport_from_pin.py",
        "pin_attribute.py",
        "sys_modules.py",
        "dynamic_name.py",
    }
    assert "pin.py" in _files(hash_imports(offenders, allow=frozenset()))


# --- at run time, against the real CLI -----------------------------------------------------------


def _drive_every_command() -> None:
    signed = typedstandards.sign(self_certifying_input())
    typedstandards.declare(declaration_input())
    withdrawal = typedstandards.withdraw(
        {"targetNodeId": signed["envelopeHash"], "reason": "a test withdrawal", "signer": signed["package"]["signer"]}
    )
    typedstandards.attest(
        {
            "type": "attestation/corroborates/v1",
            "targetNodeId": signed["envelopeHash"],
            "scope": "the whole record",
            "signer": {"bindingTier": "pseudonymous", "displayName": "Example corroborator"},
        }
    )
    bundle = typedstandards.view(signed, visibility="public", attestations=[withdrawal])
    typedstandards.verify(bundle)
    typedstandards.cli_version()


DIGEST_CONSTRUCTORS = (
    "new", "md5", "sha1", "sha224", "sha256", "sha384", "sha512", "sha3_224", "sha3_256", "sha3_384",
    "sha3_512", "shake_128", "shake_256", "blake2b", "blake2s",
)  # fmt: skip


def test_no_module_but_pin_computes_a_digest_at_run_time(
    seed: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """While every command and every helper run, record each hashlib constructor call by the
    module of the frame that made it. Only typedstandards.pin may appear; third-party libraries
    (httpx, yaml) hashing internally are not typedstandards frames and are not counted."""
    import hashlib
    import sys

    import httpx
    from support import analysis_input, synthetic_notebook

    callers: list[str] = []

    def recording(name: str, real: Any) -> Any:
        def call(*args: Any, **kwargs: Any) -> Any:
            caller = sys._getframe(1).f_globals.get("__name__", "")
            if caller == "typedstandards" or caller.startswith("typedstandards."):
                callers.append(f"{caller} called hashlib.{name}")
            return real(*args, **kwargs)

        return call

    for name in DIGEST_CONSTRUCTORS:
        monkeypatch.setattr(hashlib, name, recording(name, getattr(hashlib, name)))

    _drive_every_command()
    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(synthetic_notebook(), encoding="utf-8")
    typedstandards.badge_cell(
        "https://records.example.org/bundles/analysis.bundle.json", capture_method="script-run", notebook=notebook
    )
    typedstandards.comparison_cell(notebook, {"rows": 1}, recompute="recompute()", captured_at="2026-10-04T00:00:00Z")
    _, entry = typedstandards.pin(
        "https://files.example.org/data.csv", transport=httpx.MockTransport(lambda r: httpx.Response(200, content=b"x"))
    )
    signed = typedstandards.sign(analysis_input(queries=[entry]), output_file=notebook)
    bundle = typedstandards.view(signed, visibility="public")
    typedstandards.sidecar(bundle, notebook)
    typedstandards.show(bundle)
    typedstandards.show(bundle, typedstandards.verify(bundle), marimo=True)

    assert "typedstandards.pin called hashlib.sha256" in callers  # the recorder sees pin's one digest
    others = sorted({c for c in callers if not c.startswith("typedstandards.pin ")})
    if others:
        pytest.fail(f"a module other than pin computed a digest: {others}")


#: The CLI commands _drive_every_command runs: every command the wrapper has, signing or not.
DRIVEN = frozenset({"sign", "declare", "withdraw", "attest", "view", "verify", "--version"})


def test_every_child_inherits_the_environment(seed: str, spawned: list[dict[str, Any]]) -> None:
    before = dict(os.environ)
    _drive_every_command()
    entry = str(typedstandards.cli_entry())
    commands = {call["args"][2] for call in spawned if len(call["args"]) > 2 and call["args"][1] == entry}
    assert commands == DRIVEN
    # Failures name keys and argv only: a failing assertion's repr would otherwise print the
    # environment, which in a developer's shell or a CI runner can hold real secrets.
    for call in spawned:
        if "env" in call["kwargs"]:
            pytest.fail(f"env= passed to {call['args']}")
        if call["environ"] != before:
            pytest.fail(f"the environment changed before {call['args']}: {_changed_keys(before, call['environ'])}")
        if seed in " ".join(call["args"]):
            pytest.fail("the seed reached an argument")
        if call["stdin"] is not None and seed.encode() in call["stdin"]:
            pytest.fail("the seed reached stdin")
        if any(seed.encode() in content for content in call["files"].values()):
            pytest.fail(f"the seed reached an input file of {call['args'][2:3]}")
    if dict(os.environ) != before:
        pytest.fail(f"the environment changed: {_changed_keys(before, dict(os.environ))}")


def _changed_keys(before: dict[str, str], after: dict[str, str]) -> list[str]:
    return sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))


class RecordingEnviron(MutableMapping[str, str]):
    """os.environ, recording every key read and any read of the whole mapping."""

    def __init__(self, real: MutableMapping[str, str]) -> None:
        self.real = real
        self.keys_read: list[Any] = []
        self.read_all = False

    def __getitem__(self, key: Any) -> str:
        self.keys_read.append(key)
        return self.real[key]

    def get(self, key: Any, default: Any = None) -> Any:
        self.keys_read.append(key)
        return self.real.get(key, default)

    def __contains__(self, key: object) -> bool:
        self.keys_read.append(key)
        return key in self.real

    def __iter__(self) -> Iterator[str]:
        self.read_all = True
        return iter(self.real)

    def __len__(self) -> int:
        return len(self.real)

    def __setitem__(self, key: str, value: str) -> None:
        self.real[key] = value

    def __delitem__(self, key: str) -> None:
        del self.real[key]

    def copy(self) -> dict[str, str]:
        self.read_all = True
        return dict(self.real)


def test_wrapper_never_reads_the_seed_variable(seed: str, monkeypatch: pytest.MonkeyPatch) -> None:
    # The commands run are recorded by argv alone: the spawned fixture reads the whole environment.
    commands = set()
    entry = str(typedstandards.cli_entry())
    real_popen = subprocess.Popen

    class CommandRecorder(real_popen):  # type: ignore[misc, valid-type]
        def __init__(self, args: Any, *rest: Any, **kwargs: Any) -> None:
            argv = [str(a) for a in args]
            if len(argv) > 2 and argv[1] == entry:
                commands.add(argv[2])
            super().__init__(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", CommandRecorder)
    recorder = RecordingEnviron(os.environ)
    monkeypatch.setattr(os, "environ", recorder)
    _drive_every_command()
    assert commands == DRIVEN
    if SEED_VARIABLE in recorder.keys_read:
        pytest.fail(f"the wrapper read {SEED_VARIABLE}")
    if recorder.read_all:
        pytest.fail("the wrapper read the whole environment")

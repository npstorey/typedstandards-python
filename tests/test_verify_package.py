"""``verify(package=...)``: CLI 0.3.0's ``--package <file>``, the package's file for a commitment
view that does not carry it inline (the CLI's CHANGELOG, 0.3.0).

A mapping reaches the CLI as a temporary file, removed before the call returns; a path as given.
The CLI refuses ``--package`` beside a view that carries a package, or beside what sign printed.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from support import self_certifying_input

import typedstandards


def cli_calls(spawned: list[dict[str, Any]], command: str) -> list[dict[str, Any]]:
    entry = str(typedstandards.cli_entry())
    return [c for c in spawned if len(c["args"]) > 2 and c["args"][1] == entry and c["args"][2] == command]


def flag_values(args: list[str], flag: str) -> list[str]:
    return [args[i + 1] for i, a in enumerate(args) if a == flag]


@pytest.fixture
def split(seed: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """A view without its package, and the package."""
    signed = typedstandards.sign(self_certifying_input())
    view = typedstandards.view(signed, visibility="public", package_url="https://example.org/package.json")
    package = view.pop("package")
    assert package == signed["package"]
    return view, package


def test_package_as_a_mapping(split: tuple[dict[str, Any], dict[str, Any]], spawned: list[dict[str, Any]]) -> None:
    view, package = split
    spawned.clear()
    result = typedstandards.verify(view, package=package)
    assert result["ok"] is True
    assert result["nodeId"] == view["packageHash"]
    (call,) = cli_calls(spawned, "verify")
    (path,) = flag_values(call["args"], "--package")
    assert json.loads(call["files"][path]) == package
    assert not Path(path).exists(), "the temporary file was left behind"


def test_package_as_a_path(
    split: tuple[dict[str, Any], dict[str, Any]], tmp_path: Path, spawned: list[dict[str, Any]]
) -> None:
    view, package = split
    view_path, package_path = tmp_path / "view.json", tmp_path / "package.json"
    view_path.write_text(json.dumps(view), encoding="utf-8")
    package_path.write_text(json.dumps(package), encoding="utf-8")
    spawned.clear()
    assert typedstandards.verify(view_path, package=package_path)["ok"] is True
    (call,) = cli_calls(spawned, "verify")
    assert flag_values(call["args"], "--input") == [str(view_path)]
    assert flag_values(call["args"], "--package") == [str(package_path)]
    assert package_path.exists()


def test_without_the_package_the_cli_refuses(split: tuple[dict[str, Any], dict[str, Any]]) -> None:
    view, _ = split
    with pytest.raises(typedstandards.UsageError) as caught:
        typedstandards.verify(view)
    assert "--package" in caught.value.stderr


def test_a_view_that_carries_a_package_is_refused(seed: str) -> None:
    signed = typedstandards.sign(self_certifying_input())
    view = typedstandards.view(signed, visibility="public")
    with pytest.raises(typedstandards.UsageError) as caught:
        typedstandards.verify(view, package=signed["package"])
    assert "already carries a package" in caught.value.stderr


@pytest.mark.parametrize("bad", [42, ["package.json"]])
def test_package_types(bad: Any) -> None:
    with pytest.raises(TypeError):
        typedstandards.verify({"packageHash": "0" * 64}, package=bad)

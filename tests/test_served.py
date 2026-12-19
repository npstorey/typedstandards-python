"""A bundle a host serves reaches the CLI as given (typedstandards#136, closed by CLI 0.3.0).

CLI 0.2.0's verify exited 2 on the top-level ``trustRegistry`` that host-core inlines in every
bundle it serves under a registry, and wrappers 0.1.0 to 0.2.1 dropped that key first (G0 D9 = A).
CLI 0.3.0's verify reads the commitment view a host serves and accepts the key without reading it
(its CHANGELOG, 0.3.0), so the wrapper now passes every input as given: a path as the same path,
a mapping as a temporary file with the same keys in the same order. The fixture is such a bundle,
the host template's served first-note.bundle.json (fixtures/README.md gives its provenance).
"""

from __future__ import annotations

import copy
import hashlib  # test code only: the fixture's provenance check
import json
from pathlib import Path
from typing import Any

import pytest
from support import BUNDLE_PATH, self_certifying_input

import typedstandards
from typedstandards._cli import run

BUNDLE_SHA256 = "cb11d2a229c9695db6c7f4d6c9349ccee14f14af6c39844886480699ba2401ba"


def bundle() -> dict[str, Any]:
    return json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))


def cli_calls(spawned: list[dict[str, Any]], command: str) -> list[dict[str, Any]]:
    entry = str(typedstandards.cli_entry())
    return [c for c in spawned if len(c["args"]) > 2 and c["args"][1] == entry and c["args"][2] == command]


def input_path(call: dict[str, Any]) -> str:
    (path,) = [call["args"][i + 1] for i, a in enumerate(call["args"]) if a == "--input"]
    assert path != "-", "the document reached the CLI on standard input"
    assert call["stdin"] is None
    return path


def test_fixture_is_the_pinned_copy() -> None:
    assert hashlib.sha256(BUNDLE_PATH.read_bytes()).hexdigest() == BUNDLE_SHA256
    assert "trustRegistry" in bundle()


def test_the_cli_itself_accepts_the_key() -> None:
    """The reason the workaround is gone: the vendored CLI verifies the served bundle as served."""
    result = run("verify", ["--input", str(BUNDLE_PATH)])
    assert result["ok"] is True
    assert result["nodeId"] == bundle()["packageHash"]


def test_verify_passes_a_served_bundle_path_as_given(spawned: list[dict[str, Any]]) -> None:
    result = typedstandards.verify(BUNDLE_PATH)
    assert result["ok"] is True
    (call,) = cli_calls(spawned, "verify")
    assert input_path(call) == str(BUNDLE_PATH)


def test_verify_passes_a_served_bundle_mapping_unchanged(spawned: list[dict[str, Any]]) -> None:
    original = bundle()
    given = copy.deepcopy(original)
    result = typedstandards.verify(given)
    assert result["ok"] is True
    assert result["nodeId"] == original["packageHash"]
    assert given == original, "the caller's bundle was changed"
    (call,) = cli_calls(spawned, "verify")
    path = input_path(call)
    assert not Path(path).exists(), "the temporary file was left behind"
    received = json.loads(call["files"][path])
    assert received == original
    assert list(received) == list(original), "key order changed"


def test_a_signed_document_is_passed_as_given(seed: str) -> None:
    """What sign prints carries no trustRegistry; one added reaches the CLI, which refuses it."""
    signed = typedstandards.sign(self_certifying_input())
    signed["trustRegistry"] = {"keys": []}
    with pytest.raises(typedstandards.UsageError) as caught:
        typedstandards.verify(signed)
    assert "trustRegistry" in caught.value.stderr

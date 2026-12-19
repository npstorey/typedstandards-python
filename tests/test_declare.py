"""``declare``: CLI 0.4.0's command that signs a host's declaration, a ``content/host/v1`` record
(hub ADR-0040; spec §8.15), and the rule 0.4.0 adds to ``view``: the view of a declaration names
its trust registry (the CLI's CHANGELOG, 0.4.0; its README, "A host's declaration").

Every test signs under a fresh throwaway seed; the self-certifying ``did:key`` the CLI derives
from it stands in for a key a registry lists.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from support import SEED_VARIABLE

import typedstandards

HOST = "https://records.example.org"
REGISTRY_URL = f"{HOST}/.well-known/typed-publisher.json"


def declaration_input() -> dict[str, Any]:
    """The CLI README's host.json, with a signer whose identifier the CLI fills from the seed."""
    return {
        "hostIdentifier": HOST,
        "displayName": "Example Records",
        "listIn": ["https://typedstandards.org"],
        "recordsList": f"{HOST}/records.json",
        "signer": {"bindingTier": "pseudonymous", "displayName": "Example Records"},
    }


def cli_calls(spawned: list[dict[str, Any]], command: str) -> list[dict[str, Any]]:
    entry = str(typedstandards.cli_entry())
    return [c for c in spawned if len(c["args"]) > 2 and c["args"][1] == entry and c["args"][2] == command]


def test_declare_is_exported() -> None:
    assert "declare" in typedstandards.__all__


def test_declare_signs_a_host_declaration(seed: str, spawned: list[dict[str, Any]]) -> None:
    signed = typedstandards.declare(declaration_input())
    assert set(signed) == {"package", "envelopeHash", "signature"}
    package = signed["package"]
    assert package["type"] == "content/host/v1"
    assert package["signer"]["identifier"].startswith("did:key:z6Mk")
    assert package["metadata"]["signingKeyId"] == package["signer"]["identifier"]
    (call,) = cli_calls(spawned, "declare")
    (path,) = [call["args"][i + 1] for i, a in enumerate(call["args"]) if a == "--input"]
    assert call["stdin"] is None
    assert json.loads(call["files"][path]) == declaration_input()
    assert not Path(path).exists(), "the temporary file was left behind"


def test_declare_takes_a_path(seed: str, tmp_path: Path, spawned: list[dict[str, Any]]) -> None:
    path = tmp_path / "host.json"
    path.write_text(json.dumps(declaration_input()), encoding="utf-8")
    assert typedstandards.declare(path)["package"]["type"] == "content/host/v1"
    (call,) = cli_calls(spawned, "declare")
    assert call["args"][3:5] == ["--input", str(path)]


def test_an_unknown_key_is_refused(seed: str) -> None:
    value = declaration_input() | {"extra": 1}
    with pytest.raises(typedstandards.UsageError) as caught:
        typedstandards.declare(value)
    assert "extra" in caught.value.stderr


def test_declare_needs_the_seed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(SEED_VARIABLE, raising=False)
    with pytest.raises(typedstandards.SeedError):
        typedstandards.declare(declaration_input())


def test_the_view_of_a_declaration_names_its_trust_registry(seed: str) -> None:
    signed = typedstandards.declare(declaration_input())
    with pytest.raises(typedstandards.UsageError) as caught:
        typedstandards.view(signed, visibility="public")
    assert "--trust-registry-url" in caught.value.stderr
    served = typedstandards.view(signed, visibility="public", trust_registry_url=REGISTRY_URL)
    assert served["trustRegistryUrl"] == REGISTRY_URL
    result = typedstandards.verify(served)
    assert result["ok"] is True
    assert result["checks"]["typeResolution"] == {"status": "ok", "type": "content/host/v1"}
    assert result["lifecycle"]["status"] == "active"


def test_a_declaration_withdrawn_under_its_own_key(seed: str) -> None:
    signed = typedstandards.declare(declaration_input())
    withdrawal = typedstandards.withdraw(
        {
            "targetNodeId": signed["envelopeHash"],
            "reason": "The host is closed.",
            "signer": signed["package"]["signer"],
        }
    )
    served = typedstandards.view(
        signed, visibility="public", trust_registry_url=REGISTRY_URL, attestations=[withdrawal]
    )
    result = typedstandards.verify(served)
    assert result["ok"] is True
    assert result["lifecycle"]["status"] == "withdrawn"

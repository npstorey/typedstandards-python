"""The wrapper's own JSON reads refuse a repeated member name (typedstandards#145's remainder).

A record's JSON text is I-JSON (RFC 7493; spec §8.2), and verify-core's ``parseStrictJson``
refuses one that repeats a member name within an object; CLI 0.2.1 and host-core 0.1.2 read
every JSON input through it. The wrapper reads JSON itself in three places: ``show`` (a record
or verify result given as a path), ``sidecar`` (a view given as a path) and ``publish`` (the
host's files, and a signed record or attestation given as a path, read as host-core reads
them). Each now refuses a repeated name, naming it and the JSON Pointer of its object as
verify-core does. Otherwise a text parses exactly as ``json.loads`` parses it.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from github_stub import FakeGitHub, dumps  # publish_support puts scripts/ on the path
from publish_support import TOKEN, Docs, host, template_policy
from support import FIXTURES, self_certifying_input

import typedstandards


def strict() -> Any:
    """The module under test, imported per test, so that each test fails on its own."""
    import typedstandards._json

    return typedstandards._json


@pytest.mark.parametrize(
    ("text", "name", "pointer"),
    [
        ('{"a": 1, "a": 2}', "a", ""),
        ('{"b": [0, {"x": 1, "x": 2}]}', "x", "/b/1"),
        ('{"a": 1, "\\u0061": 2}', "a", ""),
        ('{"a/b": {"m~n": {"k": 1, "k": 2}}}', "k", "/a~1b/m~0n"),
        ('{"s": "{\\"a\\": 1, \\"a\\": 2}", "o": {"n": 1, "n": 1}}', "n", "/o"),
        ('[{"é": 1, "é": 2}]', "é", "/0"),
    ],
)
def test_a_repeated_name_is_refused(text: str, name: str, pointer: str) -> None:
    with pytest.raises(strict().RepeatedMemberNameError) as caught:
        strict().loads(text)
    assert (caught.value.member_name, caught.value.pointer) == (name, pointer)
    assert isinstance(caught.value, ValueError)
    assert str(caught.value) == (
        "JSON text is not I-JSON (RFC 7493): the member name "
        f"{json.dumps(name, ensure_ascii=False)} is repeated in the object at JSON Pointer {json.dumps(pointer)}"
    )


@pytest.mark.parametrize(
    "text",
    ['{"a": {"x": 1}, "b": {"x": 1}}', '[{"a": 1}, {"a": 2}]', '{"a": "a", "b": ["a", "a"]}', "1", '"a"', "[]"],
)
def test_any_other_text_parses_as_json_loads_parses_it(text: str) -> None:
    assert strict().loads(text) == json.loads(text)


def test_the_first_repeat_in_the_text_is_named() -> None:
    """As verify-core's left-to-right scan names it: here the root's, before the nested one."""
    with pytest.raises(strict().RepeatedMemberNameError) as caught:
        strict().loads('{"a": 1, "a": 2, "b": {"y": 1, "y": 2}}')
    assert (caught.value.member_name, caught.value.pointer) == ("a", "")


def test_the_same_member_and_pointer_as_the_cli(seed: str, tmp_path: Path) -> None:
    signed = typedstandards.sign(self_certifying_input())
    text = json.dumps(signed)
    text = text.replace('"package": {', '"package": {"summary": "an earlier value", ', 1)
    path = tmp_path / "repeated.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(typedstandards.UsageError) as cli:
        typedstandards.verify(path)
    with pytest.raises(strict().RepeatedMemberNameError) as ours:
        strict().loads(text)
    match = re.search(r'the member name "(.*?)" is repeated in the object at JSON Pointer "(.*?)"', cli.value.stderr)
    assert match is not None, cli.value.stderr
    assert (ours.value.member_name, ours.value.pointer) == match.groups() == ("summary", "/package")


def repeated_file(path: Path, source: Path) -> Path:
    text = source.read_text(encoding="utf-8")
    path.write_text(text.replace('"package": {', '"package": {"type": "x", ', 1), encoding="utf-8")
    return path


def test_show_refuses_a_record_path_with_a_repeated_name(tmp_path: Path) -> None:
    path = repeated_file(tmp_path / "bundle.json", FIXTURES / "record-active.bundle.json")
    result = FIXTURES / "record-active.verify.json"
    with pytest.raises(ValueError, match=r'is not I-JSON \(RFC 7493\): the member name "type" .* "/package"'):
        typedstandards.show(path, result)


def test_show_refuses_a_result_path_with_a_repeated_name(tmp_path: Path) -> None:
    path = tmp_path / "verify.json"
    path.write_text('{"ok": true, "ok": false}', encoding="utf-8")
    with pytest.raises(ValueError, match='the member name "ok"'):
        typedstandards.show(FIXTURES / "record-active.bundle.json", path)


def test_sidecar_refuses_a_view_path_with_a_repeated_name(tmp_path: Path) -> None:
    path = repeated_file(tmp_path / "bundle.json", FIXTURES / "record-active.bundle.json")
    with pytest.raises(ValueError, match='the member name "type"'):
        typedstandards.sidecar(path, artifact=tmp_path / "notebook.ipynb")
    assert not (tmp_path / "notebook.ipynb.record.yaml").exists()


def test_publish_refuses_a_signed_path_with_a_repeated_name(docs: Docs, tmp_path: Path) -> None:
    path = tmp_path / "signed.json"
    path.write_text(json.dumps(docs.first).replace('"package": {', '"package": {"type": "x", ', 1), encoding="utf-8")
    gh = github_with(docs)
    with pytest.raises(typedstandards.PublishRefusedError, match='I-JSON.*the member name "type"'):
        typedstandards.publish(path, host=host(gh), name="dog-licensing", title="T")
    assert gh.requests == []


def test_publish_refuses_a_host_file_with_a_repeated_name(docs: Docs) -> None:
    policy = dumps(template_policy(docs.signer)).replace(b"{", b'{"signer": "did:key:z6Mk-earlier", ', 1)
    gh = github_with(docs, policy=policy)
    with pytest.raises(typedstandards.PublishRefusedError, match="host-policy.json .*I-JSON.*the member name"):
        typedstandards.publish(docs.first, host=host(gh), name="dog-licensing", title="T")
    assert gh.writes() == []


def github_with(docs: Docs, *, policy: bytes | None = None) -> FakeGitHub:
    files: dict[str, Any] = {
        "host.json": (FIXTURES / "template-host.json").read_bytes(),
        "host-policy.json": policy if policy is not None else dumps(template_policy(docs.signer)),
        "records/first-note.signed.json": dumps(docs.note),
    }
    return FakeGitHub(files, token=TOKEN)

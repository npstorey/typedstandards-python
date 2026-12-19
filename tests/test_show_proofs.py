"""``show`` reads checks #7, #8 and #17 as the vendored CLI reads them.

CLI 0.3.0's verify reads the commitment view a host serves: check #7 checks its RFC 3161 token
and check #8 its transparency-log inclusion proof, both offline, and the log's copy of the entry
is reported not checked (the CLI's ``readings.js`` and CHANGELOG, 0.3.0 and 0.3.1). CLI 0.2.2
adds check #17, ``systemPrompt``. ``show`` names each reading as the CLI does: #7 ``verified``
or the token's reason; #8 ``included``, ``matched``, the proof's reason, ``not_verified`` or
``not_carried``; #17 its status.

The fixtures are a layout node a host serves and its proofs (fixtures/README.md gives their
provenance); the served view is the two merged, as a host serves them beside each other.
"""

from __future__ import annotations

import hashlib  # test code only: the fixtures' provenance check
import json
from typing import Any

import pytest
from support import FIXTURES

import typedstandards
from typedstandards import show

VIEW = FIXTURES / "host-served.view.json"
PROOFS = FIXTURES / "host-served.proofs.json"
VIEW_SHA256 = "01548e1dc3b4bb6fdd2c83d43c9a6cd1816fb14760516113b63d888291700b6d"
PROOFS_SHA256 = "e193701eea342b520cbee8dd667d63fdefc579aef42bc408f276eb1e23bd77f9"


def served() -> dict[str, Any]:
    view = json.loads(VIEW.read_text(encoding="utf-8"))
    proofs = json.loads(PROOFS.read_text(encoding="utf-8"))
    assert proofs["packageHash"] == view["packageHash"]
    return view | {k: v for k, v in proofs.items() if k != "packageHash"}


def line(html: str, label: str) -> str:
    start = html.index(f"<li>{label}: ")
    return html[start : html.index("</li>", start)]


def test_fixtures_are_the_pinned_copies() -> None:
    assert hashlib.sha256(VIEW.read_bytes()).hexdigest() == VIEW_SHA256
    assert hashlib.sha256(PROOFS.read_bytes()).hexdigest() == PROOFS_SHA256


def test_the_cli_verifies_the_served_view_with_its_proofs() -> None:
    record = served()
    result = typedstandards.verify(record)
    assert result["ok"] is True
    assert result["checks"]["rfc3161"]["verified"] is True
    assert result["checks"]["rekorInclusion"]["inclusionVerified"] is True
    assert result["checks"]["rekorInclusion"]["checkpointVerified"] is True
    assert result["checks"]["rekorVerified"] is None


def test_show_reads_the_token_and_the_proof() -> None:
    record = served()
    html = show(record).html
    assert line(html, "#7 Timestamp").startswith("<li>#7 Timestamp: <code>verified</code>")
    assert "freetsa.org" in line(html, "#7 Timestamp")
    eight = line(html, "#8 Transparency log")
    assert eight.startswith("<li>#8 Transparency log: <code>included</code>")
    assert f"the log’s copy of entry <code>{record['rekorEntryId']}</code> is not checked offline" in eight
    assert line(html, "#17 System prompt") == "<li>#17 System prompt: <code>not_applicable</code>"


def checks(**fields: Any) -> dict[str, Any]:
    return {"ok": False, "checks": {"hasTimestamp": False, "hasRekor": False, "rekorVerified": None} | fields}


def stamp(**fields: Any) -> dict[str, Any]:
    return checks(hasTimestamp=True, rfc3161=fields or None)


def proof(inclusion: bool, checkpoint: bool, reason: str | None = None) -> dict[str, Any]:
    found = {"inclusionVerified": inclusion, "checkpointVerified": checkpoint}
    return checks(rekorInclusion=found | ({"reason": reason} if reason else {}))


RECORD = {"packageHash": "0" * 64, "package": {"type": "content/analysis/v1"}}
WITH_ENTRY = RECORD | {"rekorEntryId": "abc"}
NOTE = '<span style="color: #555;">{}</span>'
UNCHECKED = "(the log’s copy of entry <code>{}</code> is not checked offline)"


@pytest.mark.parametrize(
    ("result", "reading"),
    [
        (checks(), NOTE.format("no RFC 3161 token carried")),
        (stamp(verified=True), "<code>verified</code>"),
        (stamp(verified=False, reason="imprint_mismatch"), "<code>imprint_mismatch</code>"),
        (stamp(), "<code>not_evaluated</code>"),
    ],
)
def test_timestamp_readings(result: dict[str, Any], reading: str) -> None:
    assert line(show(RECORD, result).html, "#7 Timestamp") == f"<li>#7 Timestamp: {reading}"


@pytest.mark.parametrize(
    ("result", "record", "reading"),
    [
        (checks(), RECORD, NOTE.format("no log entry carried")),
        (proof(True, True), RECORD, "<code>included</code>"),
        (proof(True, False, "checkpoint_unknown_anchor"), RECORD, "<code>checkpoint_unknown_anchor</code>"),
        (proof(False, False), RECORD, "<code>not_verified</code>"),
        (checks(hasRekor=True, rekorVerified=True), RECORD, "<code>matched</code>"),
        (checks(hasRekor=True, rekorVerified=False), RECORD, "<code>not_carried</code>"),
        (
            checks(),
            WITH_ENTRY,
            "<code>not_carried</code> " + NOTE.format(UNCHECKED.format("abc")),
        ),
    ],
)
def test_transparency_log_readings(result: dict[str, Any], record: dict[str, Any], reading: str) -> None:
    assert line(show(record, result).html, "#8 Transparency log") == f"<li>#8 Transparency log: {reading}"


def test_system_prompt_reading() -> None:
    html = show(RECORD, checks(systemPrompt={"status": "ok", "form": "blobRef"})).html
    assert line(html, "#17 System prompt") == "<li>#17 System prompt: <code>ok</code>, <code>blobRef</code>"
    assert "#17" not in show(RECORD, checks(systemPrompt=None)).html

"""The inputs this repository presents as examples to follow sign a conformant
``scripted-recomputation`` record: the README's quick-start, and the record each smoke script
signs (``scripts/smoke_wheel.py``, CI's wheel job; ``scripts/smoke_publish.py``, the live publish
check).

Spec v0.1.20 §8.7.5 item 7: ``queries`` holds at least one entry recording a step that produced
or obtained the content, which SHOULD name the program in ``tool`` and SHOULD pin each input it
read by SHA-256 in ``arguments``; ``trace`` is ``{"resourceSpans": []}`` when no trace was
captured; ``cost`` is ``{"model": "none"}``; ``skillMetadata`` is present. The CLI signs an input
without these, so only this test holds the examples to them.

Test inputs elsewhere that exercise what the CLI tolerates are not examples and are not checked.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path
from typing import Any

import pytest
from support import synthetic_notebook

import typedstandards as ts

ROOT = Path(__file__).parent.parent
README = ROOT / "README.md"
sys.path.insert(0, str(ROOT / "scripts"))

_SHA256 = re.compile(r"[0-9a-f]{64}")


def readme_quick_start_input() -> dict[str, Any]:
    """The mapping the README's "Use" section passes to ``ts.sign``, read as a literal."""
    text = README.read_text(encoding="utf-8")
    section = text[text.index("\n## Use\n") :]
    block = section[section.index("```python\n") + len("```python\n") :]
    tree = ast.parse(block[: block.index("```")])
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "sign"
    ]
    assert len(calls) == 1, "the quick-start has one ts.sign call"
    return ast.literal_eval(calls[0].args[0])


def smoke_wheel_input() -> dict[str, Any]:
    import smoke_wheel

    return smoke_wheel.smoke_record()


def smoke_publish_input() -> dict[str, Any]:
    import smoke_publish

    return smoke_publish.record()


def _digests(value: Any) -> list[str]:
    """Every string anywhere in ``value`` that is a hex SHA-256."""
    if isinstance(value, str):
        return [value] if _SHA256.fullmatch(value) else []
    if isinstance(value, dict):
        return [d for v in value.values() for d in _digests(v)]
    if isinstance(value, list):
        return [d for v in value for d in _digests(v)]
    return []


def item_7_problems(record: dict[str, Any]) -> list[str]:
    """What keeps ``record`` from item 7's shape, as one line each; empty when it conforms."""
    problems = []
    if not str(record.get("producerProfile", "")).startswith("scripted-recomputation/"):
        problems.append(f"producerProfile {record.get('producerProfile')!r} is not scripted-recomputation/<subtype>")
    queries = record.get("queries")
    if not isinstance(queries, list) or not queries:
        problems.append(f"queries is {queries!r}: item 7 requires at least one entry")
    else:
        runs = [
            q
            for q in queries
            if isinstance(q, dict)
            and q.get("operationType") == "script-run"
            and isinstance(q.get("tool"), str)
            and q["tool"]
            and _digests(q.get("arguments"))
        ]
        if not runs:
            problems.append("no queries entry is a program run naming its tool and pinning an input by SHA-256")
    if record.get("trace") != {"resourceSpans": []}:
        problems.append(f"trace is {record.get('trace')!r}, not {{'resourceSpans': []}}")
    if record.get("cost") != {"model": "none"}:
        problems.append(f"cost is {record.get('cost')!r}, not {{'model': 'none'}}")
    if not isinstance(record.get("skillMetadata"), dict):
        problems.append("skillMetadata is missing")
    if not record.get("prompt"):
        problems.append("prompt is missing")
    return problems


EXAMPLES = {
    "README quick-start": readme_quick_start_input,
    "scripts/smoke_wheel.py": smoke_wheel_input,
    "scripts/smoke_publish.py": smoke_publish_input,
}


@pytest.mark.parametrize("name", list(EXAMPLES))
def test_the_example_input_has_item_7s_shape(name: str) -> None:
    assert item_7_problems(EXAMPLES[name]()) == []


def test_the_readme_quick_start_signs_and_verifies(seed: str, tmp_path: Path) -> None:
    """The quick-start, as written, runs: the CLI signs its input over a notebook and the view
    verifies."""
    notebook = tmp_path / "analysis.ipynb"
    notebook.write_text(synthetic_notebook(), encoding="utf-8")
    signed = ts.sign(readme_quick_start_input(), output_file=notebook)
    assert signed["package"]["queries"] == readme_quick_start_input()["queries"]
    assert signed["package"]["trace"] == {"resourceSpans": []}
    assert ts.verify(ts.view(signed, visibility="public", title="Example analysis"))["ok"] is True

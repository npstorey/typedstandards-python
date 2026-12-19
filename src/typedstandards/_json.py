"""JSON as a record's reader must read it: I-JSON (RFC 7493; spec §8.2; typedstandards#145).

``loads`` refuses a text that repeats a member name within an object, and otherwise returns
exactly what ``json.loads`` returns. It ports verify-core's ``parseStrictJson``
(``packages/verify-core/src/strict-json.ts`` in typedstandards): after the text parses, one
left-to-right scan names the first repeated name and the JSON Pointer (RFC 6901) of the object
that holds it. Names compare after unescaping, so ``"a"`` repeats ``"\\u0061"``; the same name
in two objects is not a repeat. The CLI and host-core read every JSON input through
``parseStrictJson``; the wrapper reads its own inputs through this.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any


class RepeatedMemberNameError(ValueError):
    """A JSON text repeats a member name within one object, so it is not I-JSON (RFC 7493)."""

    def __init__(self, member_name: str, pointer: str) -> None:
        self.member_name = member_name
        #: The JSON Pointer of the object that holds the name: ``""`` for the top-level value.
        self.pointer = pointer
        #: The message without its subject, for a reader to put a file's name before it.
        self.detail = (
            f"is not I-JSON (RFC 7493): the member name {json.dumps(member_name, ensure_ascii=False)} "
            f"is repeated in the object at JSON Pointer {json.dumps(pointer)}"
        )
        super().__init__(f"JSON text {self.detail}")


def _segment(name: str) -> str:
    return "/" + name.replace("~", "~0").replace("/", "~1")


def _string_end(text: str, start: int) -> int:
    """The index of the quote that closes the string opening at ``start``, in text known to be JSON."""
    i = start + 1
    while True:
        c = text[i]
        if c == "\\":
            i += 2
        elif c == '"':
            return i
        else:
            i += 1


def _refuse_repeated_names(text: str) -> None:
    # Each frame: [names seen (None for an array), expecting a name, current name, element index].
    stack: list[list[Any]] = []
    segments: list[str] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            end = _string_end(text, i)
            top = stack[-1] if stack else None
            if top is not None and top[0] is not None and top[1]:
                raw = text[i + 1 : end]
                name = json.loads(text[i : end + 1]) if "\\" in raw else raw
                if name in top[0]:
                    raise RepeatedMemberNameError(name, "".join(_segment(s) for s in segments))
                top[0].add(name)
                top[2] = name
                top[1] = False
            i = end
        elif c in "{[":
            if stack:
                parent = stack[-1]
                segments.append(parent[2] if parent[0] is not None else str(parent[3]))
            stack.append([set() if c == "{" else None, c == "{", "", 0])
        elif c in "}]":
            stack.pop()
            if stack:
                segments.pop()
        elif c == ",":
            top = stack[-1]
            if top[0] is not None:
                top[1] = True
            else:
                top[3] += 1
        i += 1


def loads(text: str | bytes, *, parse_constant: Callable[[str], Any] | None = None) -> Any:
    """``json.loads(text)``, refusing a repeated member name with :class:`RepeatedMemberNameError`.

    Bytes are decoded as ``json.loads`` decodes them; a text that is not JSON raises what
    ``json.loads`` raises.
    """
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode(json.detect_encoding(text), "surrogatepass")
    value = json.loads(text, parse_constant=parse_constant)
    _refuse_repeated_names(text)
    return value

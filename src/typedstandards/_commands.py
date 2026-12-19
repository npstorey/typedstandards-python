"""The six pass-through commands: ``sign``, ``declare``, ``withdraw``, ``attest``, ``view``, ``verify``.

Each takes the CLI's inputs as Python values and returns the CLI's stdout parsed as JSON.
An input given as a mapping is written as JSON to a temporary file, whose path the CLI reads and
which is removed before the call returns; a ``str`` or ``os.PathLike`` is a path the CLI reads.
No input reaches the CLI through a pipe: the CLI (0.2.0 to 0.4.0) reads ``--input -`` with a
synchronous read that fails with EAGAIN on a document larger than a pipe buffer holds
(typedstandards#138). The
wrapper computes nothing the format defines: the CLI builds, signs, hashes and verifies.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from ._cli import run

#: An input: a JSON object as a mapping, or the path of a JSON file.
Input = Mapping[str, Any] | str | os.PathLike[str]


def _json_bytes(value: Mapping[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")


@contextmanager
def _input_args(value: Input, flag: str) -> Iterator[list[str]]:
    """``[flag, path]`` for one input. A mapping is written to a temporary file, removed when the
    block exits, whether the CLI succeeded or not."""
    if isinstance(value, Mapping):
        with tempfile.TemporaryDirectory(prefix="typedstandards-input-") as directory:
            yield [flag, _as_file(value, directory, "input.json", flag)]
    elif isinstance(value, (str, os.PathLike)):
        yield [flag, os.fspath(value)]
    else:
        raise TypeError(f"{flag} takes a mapping (written to a temporary file) or a path, not {type(value).__name__}")


def _as_file(value: Input, directory: str, name: str, what: str) -> str:
    if isinstance(value, Mapping):
        path = Path(directory) / name
        path.write_bytes(_json_bytes(value))
        return str(path)
    if isinstance(value, (str, os.PathLike)):
        return os.fspath(value)
    raise TypeError(f"{what} takes a mapping or a path, not {type(value).__name__}")


def sign(
    input: Input,
    *,
    output_file: str | os.PathLike[str] | None = None,
    output_url: str | None = None,
    content_type: str | None = None,
) -> dict[str, Any]:
    """``typedstandards sign``: build and sign a record from an envelope input.

    ``output_file`` signs a file's bytes inline under ``raw-bytes/v1``; with ``output_url``, by
    reference as a BlobRef (``content_type`` names its type). Returns
    ``{package, envelopeHash, signature}``. The CLI reads the signing seed from its own
    environment, which it inherits from this process.
    """
    with _input_args(input, "--input") as args:
        if output_file is not None:
            args += ["--output-file", os.fspath(output_file)]
        if output_url is not None:
            args += ["--output-url", output_url]
        if content_type is not None:
            args += ["--content-type", content_type]
        return run("sign", args)


def declare(input: Input) -> dict[str, Any]:
    """``typedstandards declare`` (CLI 0.4.0): sign a host's declaration, a ``content/host/v1``
    record (hub ADR-0040; spec §8.15), from ``hostIdentifier``, ``signer`` and the declaration's
    optional fields. Returns ``{package, envelopeHash, signature}``, the shape :func:`sign`
    returns. The CLI reads the signing seed from its own environment, as for :func:`sign`.

    :func:`view` of the result, with ``trust_registry_url`` (which the CLI requires for a
    declaration), is the file a host serves at ``/.well-known/typed-host.json``.
    """
    with _input_args(input, "--input") as args:
        return run("declare", args)


def withdraw(input: Input) -> dict[str, Any]:
    """``typedstandards withdraw``: sign an ``attestation/withdraws/v1``. Returns ``{node, nodeId, signature}``."""
    with _input_args(input, "--input") as args:
        return run("withdraw", args)


def attest(input: Input) -> dict[str, Any]:
    """``typedstandards attest``: sign a ``supersedes``, ``revises``, ``corroborates`` or ``contradicts``
    attestation. Returns ``{node, nodeId, signature}``."""
    with _input_args(input, "--input") as args:
        return run("attest", args)


def view(
    signed: Input,
    *,
    visibility: str,
    attestations: Iterable[Input] = (),
    trust_registry_url: str | None = None,
    package_url: str | None = None,
    title: str | None = None,
) -> dict[str, Any]:
    """``typedstandards view``: build the commitment view a host serves, with the package inline.

    ``signed`` is what :func:`sign` or :func:`declare` returned (or its path); each of
    ``attestations`` is what :func:`withdraw` or :func:`attest` returned (or its path). Mappings
    are written to temporary files, removed before this returns. The CLI requires
    ``trust_registry_url`` for a host's declaration (CLI 0.4.0).
    """
    if isinstance(attestations, (Mapping, str, os.PathLike)):
        raise TypeError("attestations takes a list of attestations, not one")
    with tempfile.TemporaryDirectory(prefix="typedstandards-view-") as directory:
        args = ["--signed", _as_file(signed, directory, "signed.json", "signed"), "--visibility", visibility]
        for i, attestation in enumerate(attestations):
            args += ["--attestation", _as_file(attestation, directory, f"attestation-{i}.json", "attestations")]
        if trust_registry_url is not None:
            args += ["--trust-registry-url", trust_registry_url]
        if package_url is not None:
            args += ["--package-url", package_url]
        if title is not None:
            args += ["--title", title]
        return run("view", args)


def verify(
    input: Input,
    *,
    package: Input | None = None,
    blobs: Iterable[str | os.PathLike[str]] = (),
    full: bool = True,
) -> dict[str, Any]:
    """``typedstandards verify``: verify what :func:`sign` or :func:`view` printed, offline.

    ``full`` (the default) passes ``--json``, so the result carries every check's fields
    (``checks``) and the lifecycle resolution (``lifecycle``) beside ``ok``, ``nodeId`` and
    ``failures``. ``package`` is the package, as a mapping or the path of its JSON, for a
    commitment view that does not carry it inline (``--package``, CLI 0.3.0); the CLI refuses it
    beside a view that carries one. ``blobs`` are local files for the record's BlobRefs. A record
    that does not verify raises :class:`~typedstandards.errors.VerificationError`, whose
    ``document`` is the verdict. A bundle a host serves, with its top-level ``trustRegistry``, reaches the CLI as
    given (CLI 0.3.0 accepts the key; typedstandards#136).
    """
    if isinstance(blobs, (str, os.PathLike)):
        raise TypeError("blobs takes a list of paths, not one")
    if package is not None and not isinstance(package, (Mapping, str, os.PathLike)):
        raise TypeError(f"package takes a mapping or a path, not {type(package).__name__}")
    with tempfile.TemporaryDirectory(prefix="typedstandards-verify-") as directory:
        args = ["--input", _as_file(input, directory, "input.json", "--input")]
        if package is not None:
            args += ["--package", _as_file(package, directory, "package.json", "package")]
        for blob in blobs:
            args += ["--blob", os.fspath(blob)]
        if full:
            args.append("--json")
        return run("verify", args)

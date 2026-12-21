# Changelog

## Unreleased

- `scripts/publish.sh` names the PyPI token's env file by an absolute path,
  `"$HOME/.config/typedstandards/pypi.env"`, in its header, in the live command the dry run prints
  and in both error texts, so the printed command works pasted from any directory. It gave a
  relative name, which failed when the command ran from the checkout.
- The README's quick-start and the records `scripts/smoke_wheel.py` and `scripts/smoke_publish.py`
  sign carry spec v0.1.20 §8.7.5 item 7's shape for a `scripted-recomputation/` record: at least
  one `queries` entry (a program run naming its `tool` and pinning its input by SHA-256 in
  `arguments`) and `trace` `{"resourceSpans": []}`. They carried `queries` `[]` and `trace` `{}`,
  which the CLI signs and the profile does not admit. `tests/test_example_inputs.py` holds the
  three to that shape and signs and verifies the quick-start's input as written.
- Tests: the seed scanner (`tests/guards.py`) folds expressions of string literals before matching
  (`+`, `sep.join` over a list or tuple of literals, an f-string of literals), so the seed
  variable's name built at run time from literals is caught; the offender tree gains one module of
  each kind. The run-time guards drive `declare`, and both assert the set of commands they drove.
  `tests/test_publish_script.py` evaluates each `--env-file` the publish script prints.

## 0.3.0 — 2026-12-19

- The vendored CLI moves from `@typedstandards/cli` 0.2.0 to 0.4.0 (`CLI_VERSION = "0.4.0"`). The
  vendored tree now holds produce-core 0.10.0, verify-core 0.16.1, `@noble/curves` and
  `@noble/hashes` 2.5.1, and canonicalize 5.1.0. canonicalize 5.1.0 declares Node 22 or later; the
  CLI declares 20.19 or later, and the full suite passes on Node 20.19.0 (measured on macOS, not
  in CI), so the stated floor stays 20.19.
- `declare(input)`: CLI 0.4.0's `declare`, which signs a host's declaration, a `content/host/v1`
  record (hub ADR-0040; spec §8.15), and returns `{package, envelopeHash, signature}`. CLI 0.4.0's
  `view` of a declaration requires `trust_registry_url`; without it, `view` raises `UsageError`.
- `verify(input, *, package=None, ...)`: CLI 0.3.0's `--package <file>`, the package for a
  commitment view that does not carry it inline, as a mapping (a temporary file) or a path.
- `verify` passes a bundle a host serves to the CLI as given. Wrappers 0.1.0 to 0.2.1 removed its
  top-level `trustRegistry` first (typedstandards#136); CLI 0.3.0 accepts the key. CLI 0.3.0 also
  reads a served view's RFC 3161 token (check #7) and transparency-log inclusion proof (check #8)
  offline, and reports the log's copy of the entry not checked on stderr, which the wrapper logs.
- `verify --json` gains `checks.systemPrompt` (check #17, CLI 0.2.2). The CLI refuses a JSON text
  that repeats a member name within an object with exit 2, `UsageError` (CLI 0.2.1,
  typedstandards#145).
- `show` reads checks #7, #8 and #17 as the CLI does: #7 `verified` (with the TSA) or the token's
  reason; #8 `included` (with the log's origin), `matched`, or the proof's reason, and for a view
  that names a log entry, "the log's copy of entry <id> is not checked offline"; #17 its status.
  0.2.1 read #7 from a field verify-core does not emit, and read #8 from `hasRekor` alone, so a
  served view with a verified inclusion proof read "no log entry carried".
- `show` and `sidecar` given a path, and `publish` for a host file or a signed or attestation path,
  refuse a JSON text that repeats a member name within an object, naming the member and the JSON
  Pointer of its object, as verify-core's `parseStrictJson` does (typedstandards#145's remainder).
  `show` and `sidecar` raise `ValueError`; `publish` raises `PublishRefusedError` before any write.
- Tests: `tests/fixtures/record-*.verify.json` are re-captured with CLI 0.4.0 by
  `tests/fixtures/capture_verify.py`, which signs nothing (the only change is `systemPrompt`), and
  `show-*.html` gain the #17 line. `host-served.view.json` and `host-served.proofs.json` are the
  CLI's own commitment-view fixtures, copied byte for byte.

## 0.2.1 — 2026-10-10

- The token reaches each request through an `httpx.Auth` that holds it and withholds it from its
  `repr`, with a given `client=` or the client the call builds; no header dict carries it. When an
  exception escapes a request, the locals of the frames it carries (httpx's, httpcore's and h11's
  included) are cleared before it propagates, so a traceback with frame locals does not show the
  token. Tested with httpx's mock transport and with its real transport over a failing stream.
- `GitHubPagesHost`'s errors never quote their argument. A `repository` or `branch` with a part
  shaped like a GitHub token (a token prefix, then 30 or more token characters) is refused; a
  short name with a token prefix is accepted.

## 0.2.0 — 2026-10-09

- `publish(signed, *, host, title, name=None, notebook=None, role="notebook", revises=None)` and
  `publish_attestation(node, *, host, name)`: write a signed record, or a withdrawal or other
  lifecycle attestation on one, to a GitHub Pages host made from the host template's publish mode,
  as one commit through the Git Data API (typedstandards#141). `GitHubPagesHost(repository, *,
  branch="main", token=None, ...)` names the repository; the token is `token=`, else
  `TYPEDSTANDARDS_GITHUB_TOKEN`, a fine-grained token. The default name is the notebook's stem,
  the record's date and the first eight hex of its `envelopeHash`. A record whose `envelopeHash`
  any listed entry carries is not written again, under any name, and the receipt names that entry;
  a listed name with another record needs `revises=`. What host-core's build would refuse is
  refused before any write. Refusals raise
  `PublishRefusedError` before any write; an API error, or a second non-fast-forward, raises
  `PublishError`. The receipt is `{name, commit, bundle_url, verify_url, registry_url, written,
  run}`, with `run` `None`.
- README: publishing, the token, and the seed in a hosted notebook and in GitHub Codespaces.

## 0.1.1 — 2026-10-05

- Fixed: every mapping input to `sign`, `withdraw`, `attest` and `verify` reaches the CLI as a
  temporary file, removed before the call returns, and no longer on standard input. A document
  larger than a pipe buffer holds, such as a served bundle that signs a notebook inline, failed
  with `UsageError` (`--input - cannot be read: EAGAIN`) (npstorey/typedstandards-python#6,
  npstorey/typedstandards#138). `verify` still drops only a bundle's top-level `trustRegistry`.

## 0.1.0 — 2026-10-04

- `sign`, `withdraw`, `attest`, `view` and `verify`: pass-throughs to `@typedstandards/cli` 0.2.0,
  vendored into the wheel at build time and run as a child process with the inherited environment.
  Each returns the CLI's stdout parsed as JSON.
- A Node locator: `TYPEDSTANDARDS_NODE`, then `node` on `PATH`; floor 20.19.0.
- Exit codes 1 to 4 raise `VerificationError`, `UsageError`, `SeedError` and `InternalError`, under
  `CliError`; a missing or old Node raises `NodeLocatorError`.
- `verify` drops a bundle's top-level `trustRegistry` before the CLI sees it (typedstandards#136).
- `CLI_VERSION = "0.2.0"` and `cli_version()`.
- `pin(url)`: fetches once and returns the bytes with a `queries[]` retrieval entry (`url`,
  `sha256`, `bytes`, `httpStatus`, `fetchedAt`; `rowsUpdatedAt` and `datasetId` for a portal
  resource); `save=` writes both.
- `badge_cell`: the verifier badge as a notebook's first cell, or a `mo.md` cell's source; no hash
  and no time in the cell.
- `comparison_cell`: the spec §8.7.4 comparison cell, appended as the last cell; values must be
  literals.
- `sidecar`: `<artifact file name>.record.yaml` from `view`'s output, without `package` and
  `trustRegistry`.
- `show`: HTML for Jupyter (`_repr_html_`) or Marimo (`mo.Html`) from a record and its
  `verify --json` result.
- `badge_cell` no longer reads a URL's host and port as a time: `https://192.168.1.10:8080/…` is
  accepted. A date or time in the URL's path, query or fragment (as written or percent-encoded) or
  in a fact is refused.
- README: only the calls that run the CLI need Node (the five commands, `cli_version()`, and
  `show` without a result); its links are absolute, so they resolve on the PyPI page.

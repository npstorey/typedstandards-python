# Test fixtures

Each file is a verbatim copy, byte for byte, of a file in another repository at a stated commit.
A test pins each copy's SHA-256, so a changed byte fails the suite. JSON takes no comments, so the
provenance is recorded here.

| File | Source | Read at | Last changed at | SHA-256 | Pinned by |
|---|---|---|---|---|---|
| `reference-golden.json` | `npstorey/typedstandards`, `packages/produce-core/src/__fixtures__/reference-golden.json` | `116882a` | `ea75a1d` | `d2bcfc2bc017b07502b3b00c3aa16de402df134128a374b4582650b79fb501c1` | `tests/test_golden.py` |
| `first-note.bundle.json` | `npstorey/typedstandards-host-template`, `docs/bundles/first-note.bundle.json` | `70bfd18` | `26dff9b` | `cb11d2a229c9695db6c7f4d6c9349ccee14f14af6c39844886480699ba2401ba` | `tests/test_served.py` |
| `template-host.json` | `npstorey/typedstandards-host-template`, `host.json` | `70bfd18` | `26dff9b` | `8a80c9ea344196ac2b27b3a91eb3439f9217e72c5491b18540d253925b28a6fe` | `tests/test_publish.py` |
| `template-host-policy.json` | `npstorey/typedstandards-host-template`, `host-policy.json` | `70bfd18` | `8b88a98` | `9150db40fee1f2e17bf09d128c080f0bee9a3ac0c8bda9dbd0467e11a144c0f8` | `tests/test_publish.py` |
| `host-served.view.json` | `npstorey/typedstandards`, `packages/cli/fixtures/host-served/770ed52e2abfc0c7d4626953c9f715c11a50e63bd911fa2bed56b77a76fe0ee7.json` | `9a95add` | `cdca25e` | `01548e1dc3b4bb6fdd2c83d43c9a6cd1816fb14760516113b63d888291700b6d` | `tests/test_show_proofs.py` |
| `host-served.proofs.json` | `npstorey/typedstandards`, `packages/cli/fixtures/host-served/770ed52e2abfc0c7d4626953c9f715c11a50e63bd911fa2bed56b77a76fe0ee7.proofs.json` | `9a95add` | `cdca25e` | `e193701eea342b520cbee8dd667d63fdefc579aef42bc408f276eb1e23bd77f9` | `tests/test_show_proofs.py` |

Re-derive any copy with `git -C <repository> show <commit>:<path> > tests/fixtures/<file>`.

- **`reference-golden.json`** holds 9 envelope cases and 6 attestation cases, captured from the
  reference implementation as its `_meta` records. No npm tarball ships it, so the tests carry
  this copy. `tests/test_golden.py` replays the 9 envelope cases through `sign` and the
  `withdraws` case through `withdraw`. It carries the reference platform's own identifiers, as it
  does in its source repository.
- **`template-host.json`** and **`template-host-policy.json`** are the files a host made from the
  template starts with. `tests/test_publish.py` starts its fake host's `main` from them: the
  manifest as is, and the policy with its `signer` set to the test key and `notebook` added to the
  active rule's roles, as the template's publish mode does (typedstandards#141 G0-3). One test
  keeps the policy as shipped and shows `publish`'s default role refused under it.
- **`host-served.view.json`** and **`host-served.proofs.json`** are the layout node the CLI's own
  tests read for its 0.3.0 commitment-view support: a platform-signed `content/layout/v1` node's
  commitment view with its package inline, and its RFC 3161 token, transparency-log entry id,
  inclusion proof and entry body. The CLI's fixtures README records their source, a public
  website's `/.well-known/layouts/` files. `tests/test_show_proofs.py` merges the two, as a host
  serves them, verifies the result through the vendored CLI (both proofs verify offline) and
  renders it with `show`. They carry the reference platform's own identifiers, as they do in
  their source repository.
- **`first-note.bundle.json`** is the bundle the host template serves, written by
  `@typedstandards/host-core` 0.1.1 with a top-level `trustRegistry`. `tests/test_served.py`
  verifies it through the wrapper, which passes it to the CLI as served (CLI 0.3.0 accepts the
  key; typedstandards#136).

## Captured outputs

These files are not copies of another repository's file: each is the output of a stated command,
captured once and committed. A test pins each one's SHA-256 too.

| File | Captured from | Command | Date | SHA-256 | Pinned by |
|---|---|---|---|---|---|
| `badge-golden.json` | `@typedstandards/host-core`'s `links.ts` at typedstandards `116882a` (`packages/host-core/src/links.ts`), run by Node 24.21.0 | below | 2026-10-03 | `bd70f819249e8f8a5f3cf1245cbd521c32e3671623a4d3d6e009f71ae6661eaa` | `tests/test_badge.py` |
| `record-active.signed.json` | the wrapper's `sign`, through the vendored `@typedstandards/cli` 0.2.0, Node 24.21.0 | `capture_records.py` | 2026-10-03 | `6a43fcbbd205a94ad71b94c7600b61c740177568b345af2744a947236285abfc` | `tests/test_fixtures.py` |
| `record-active.bundle.json` | the wrapper's `view` of the above | `capture_records.py` | 2026-10-03 | `aa75bd9ad6f7c101ee2c3a96373e97826e6fae6dfa172bdc1e84bf69efcf5937` | `tests/test_fixtures.py` |
| `record-active.verify.json` | the wrapper's `verify` (`--json`) of the bundle, through the vendored CLI 0.4.0, Node 24.22.1 | `capture_verify.py` | 2026-12-19 | `1729a1b487de8a90c63e7caf4888123b1ca2562e9cf989539330d9181e95c762` | `tests/test_fixtures.py` |
| `record-withdrawn.signed.json` | the wrapper's `sign`, as above | `capture_records.py` | 2026-10-03 | `cbc91d561707f1e10034ff01a5cd587fb52276bae79f626665b14aa8d4bf5a9b` | `tests/test_fixtures.py` |
| `record-withdrawn.withdrawal.json` | the wrapper's `withdraw` of that record, same key | `capture_records.py` | 2026-10-03 | `42bfe9b0ee86ba5b219c62a472a1d0e8ee45b5191fc7a7dd8cde842b69859a2e` | `tests/test_fixtures.py` |
| `record-withdrawn.bundle.json` | the wrapper's `view` of the record with the withdrawal | `capture_records.py` | 2026-10-03 | `33b608d24e36beca3314fde938513252380e2ffbeaff3312e4dcb4f58482d2eb` | `tests/test_fixtures.py` |
| `record-withdrawn.verify.json` | the wrapper's `verify` (`--json`) of the bundle, as above | `capture_verify.py` | 2026-12-19 | `50c62cc816b4f501eff8d2dcde3e6550ec2e8f70deb02c4398168048d054924a` | `tests/test_fixtures.py` |
| `show-active.html` | `typedstandards.show` of `record-active.bundle.json` with `record-active.verify.json`, plus a newline | below | 2026-12-19 | `368ce0805e3d41280274f5fb63d91a1ef2054c4973d967481850d0bf68852560` | `tests/test_show.py` (byte-equal) |
| `show-withdrawn.html` | the same for the withdrawn record | below | 2026-12-19 | `709c35c44aa7df5715cb4aeb2d81a4fc4f97abe8c939f4cbe494a8e69760e6d4` | `tests/test_show.py` (byte-equal) |

- **`badge-golden.json`** holds six bundle URLs, each with what host-core's own
  `buildVerifyHref(CANONICAL_ORIGIN, url)` and `buildEmbedMarkdown(CANONICAL_ORIGIN, url)`
  return for it. The URLs cover the characters `encodeURIComponent` leaves unescaped, a space and
  query characters, non-ASCII text and a literal `%`, and the characters it must escape. The first
  is the host template's served bundle, whose Markdown is the template's README line 9 at
  `70bfd18`. `tests/test_badge.py` asserts the wrapper's link and Markdown equal each case byte for
  byte. To re-capture: write `links.ts` out with
  `git -C <typedstandards> show 116882a:packages/host-core/src/links.ts > links.ts`, then run with
  Node 24 (which strips the file's types) a module that imports `buildVerifyHref`,
  `buildEmbedMarkdown` and `CANONICAL_ORIGIN` from `./links.ts`, maps the six URLs to
  `{url, verify, markdown}`, and prints `JSON.stringify({ cases }, null, 1)` and a newline.

- **`record-*.json`** are two records signed through the wrapper under a throwaway seed, generated
  for the capture and never stored: an active analysis notebook (a synthetic notebook with the
  badge cell and the comparison cell, role `analysis`) and a claim (role `claim`), withdrawn by
  the same key with a stated reason. Each carries a `vcsRef` to a fictional repository and its
  role under `extensions`. The command, run from the repository root on 2026-10-03 with Node
  24.21.0 and the vendored CLI 0.2.0:

  ```sh
  TYPEDSTANDARDS_SIGNING_SEED_B64="$(openssl rand -base64 32)" uv run python tests/fixtures/capture_records.py
  ```

  A new run signs with a new key, so it writes different signatures, `did:key`s and hashes, and
  the pinned SHA-256s must be updated with it. The documents carry the throwaway key's public
  `did:key`, which `.gitleaks.toml` allows. `tests/test_fixtures.py` checks that the vendored CLI's
  `verify --json` of each bundle still equals the captured document; `tests/test_sidecar.py` builds
  a fresh `view` from each `*.signed.json` through the CLI; `tests/test_show.py` renders from the
  captured bundles and `verify` documents without Node.

- **`record-*.verify.json`** were re-captured on 2026-12-19, when the wrapper moved to CLI 0.4.0,
  by `capture_verify.py`, which verifies the committed bundles again and signs nothing: CLI
  0.2.2's `verify --json` adds `checks.systemPrompt` (check #17), and nothing else changed. The
  signed records, the withdrawal and the bundles are the 2026-10-03 capture.

- **`show-*.html`** are this package's own rendering of the two captured records, committed so
  that a change to `show`'s output, intended or not, fails `tests/test_show.py`, which asserts the
  rendering equals the file byte for byte. They are written by
  `sys.stdout.buffer.write((typedstandards.show(bundle, result).html + "\n").encode())` with each
  record's bundle and verify document loaded from this directory. Regenerate them only with a
  deliberate change to the rendering.

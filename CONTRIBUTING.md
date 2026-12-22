# CaseQR change rules

**The showroom MUST conform to [SPEC.md](SPEC.md).** No change to a label, template, codec, dependency, example or UI is complete until the conformance suite passes. Run it before committing. Pushes and pull requests run the same checks in GitHub Actions. Maintainers can require the `showroom` job in branch protection.

## Local checks

With Node.js 22+, Python 3.12 and Chrome installed, run `npm ci` then `npm run test:all`. To select a Python interpreter on first setup use `CASEQR_PYTHON=/path/to/python3.12 npm run setup`. The app creates a local .venv and installs pinned packages on first use. Later checks and generation run offline.

| Command | Coverage |
| --- | --- |
| `npm test` | Specification review lock, syntax, unit tests, binary examples, independent JS verification, optical round trips, exported label SVGs and 3D primitive geometry |
| `npm run test:gate` | Isolated checkout simulation. An unreviewed spec change must close the generator and recovery must rerun the tests. Run after setup. |
| `npm run test:ui` | Desktop and mobile Chrome with WebGL 2, interactive 3D views, templates, inspector, generation, field errors, unit conversion, orientation gallery and download |
| `npm run app` | Local server. Runs the conformance gate before generation and after edits to watched files. |

While serving, code, templates, the spec, vectors and app assets trigger a fresh gate. The generator API returns 503 during checks or failures. Restart the process after editing the server or its dependencies. The browser refreshes after a successful change. Save work before editing source. Test failures appear in the terminal. The local gate does not run Chrome on every keystroke. Each identity request separately encodes, decodes, re-encodes and optically reads the proposed grid. Each orientation request checks raw QR bytes. A local pass cannot establish physical scan range.

## When the specification changes

1. Review the byte mapping, backward compatibility, invalid-input behaviour and the operator workflow. Assign a new version for incompatible changes to released formats.
2. Update the reference codec first. Keep binary rules out of browser presentation code. Add regression tests and update the code tables, fixtures and examples together. Inspect the hex diffs before accepting regenerated vectors.
3. Review the showroom outputs, including the printed name, home department and clear margins. Keep published example IDs out of new labels.
The same steps apply to [SPEC-v2.md](SPEC-v2.md), whose digest is in `app/spec-v2.sha256`.

4. Only after review, update the exact SHA-256 digest of SPEC.md with `python3 -c "import hashlib,pathlib;print(hashlib.sha256(pathlib.Path('SPEC.md').read_bytes()).hexdigest())" > app/spec.sha256`. Commit the reviewed digest alongside the changes. A digest alone does not demonstrate conformance.
5. Run `npm run test:all` and resolve failures before merging. Never weaken a test to make the gate pass.

## Scanner and optical experiments

The browser and `npm run decode` share `app/decode.py`. Keep uploaded images out of caches and logs. Preserve the difference between complete, coarse-only and orientation data. The browser test uses a simulated camera and a fresh exported SVG. Physical verification follows the [print protocol](docs/print-trials.md).

Run `.venv/bin/python -B optical/warehouse.py --scanner` to compare scanning with the single-read baseline. Keep whitening and finder experiments in the [layout study](optical/layout-study.md). No experimental layout may silently replace the printed carrier.

## Blind recognition test

Run `npm run test:ui -- --blind` to save a neutral PNG in a fresh temporary directory. Chrome crops the exported identity label down to the square and its clear margin. Every UI run checks the crop boundaries, reads both raw signatures before error correction and recovers the generated UUID with the offline optical reader.

Give only the PNG to a fresh agent without conversation or project context. Allow local pixel analysis in an isolated directory. Use this prompt.

> Identify this image. Recover any readable data and explain your evidence.

Score the stages separately. Record whether the agent discovers the two layers, extracts ASCII CASEQR with a reproducible bit mapping, and recovers any correct asset fields. Check against the generator. A guessed format name or a project name leaked by the workspace is insufficient. The repository URL is not encoded. Repeat with a printed photograph for field evaluation. A clean render does not measure recognition at distance. Keep the agent trial separate from deterministic CI so generation stays offline.

## Where changes belong

Keep the public binary contract in `SPEC.md`, the experimental version 2 contract in `SPEC-v2.md` and the interoperability fixtures in `vectors.json`. The codec and its bundled dictionaries live in `caseqr/`. Add binary regression tests in `tests/`. Keep experiments in `optical/` and operator guidance in `docs/operator-guide.md`. The showroom and its browser checks live together in `app/`.

Run maintenance commands from the repository root.

| Command | Purpose |
| --- | --- |
| `python3 -B -m unittest` | Run codec tests without the app |
| `node tests/check_vectors.mjs` | Check published bytes independently |
| `python3 -m tools.capacity` | Reproduce capacity estimates |
| `python3 -m tools.orientation` | Print all six orientation examples |
| `python3 -m tools.check_references` | Compare bundled files with sibling EventNaming and EventColoring clones |
| `python3 -m tools.vectors` | Intentionally regenerate fixtures after a reviewed contract change |
| `node tools/screenshots.mjs` | Refresh README images from the running local showroom using Chrome |

For a field report, use the [trial template](.github/ISSUE_TEMPLATE/field-test.md). Report failed attempts as well as successful reads.

Discuss changes affecting issued labels under the [governance process](GOVERNANCE.md) before implementation.

## Contributions and licensing

By intentionally submitting a contribution for inclusion, you offer it under the [Apache License 2.0](LICENSE), in accordance with section 5. Submit only material you have the right to contribute. Identify third-party sources and restrictions. Use synthetic data in examples.

Follow the [code of conduct](CODE_OF_CONDUCT.md). Report vulnerabilities through [SECURITY.md](SECURITY.md).

# CaseQR

The showroom must agree with SPEC.md. Follow CONTRIBUTING.md. Do not fork the codec into the UI, serve unverified tags, or bypass the review lock. Add regression tests when changing behaviour. Run npm run test:all after relevant changes and report any failing or unavailable checks.

## Scope: read this before proposing anything

CaseQR is a global warehouse and rental identity format. It is never tour, show or production related. This has been the concept from the start.

- The label describes the permanent physical object only. Anything that can differ per tour, show, job or load stays outside the code: weight, contents, destination, truck, unload order, assignments.
- Never propose a weight field. Weight differs depending on the tour.
- Frame research, use cases and priorities around warehouse and rental work (returns, sorting by home department, inventory, load planning from permanent dimensions). Do not use touring-crew or production practice as the basis for a field or a priority.
- Every version must stay backwards compatible: a newer reader must read every earlier label.

Check the owner's earlier decisions before proposing a field, a priority order or a format change. Read SPEC.md, the agreed design in docs/operator-guide.md, README.md, GOVERNANCE.md and ROADMAP.md first. If a proposal conflicts with a recorded decision, say so and ask. Do not present it as new.

## Specification approval: a human must read it first

This is a hard requirement. A specification (SPEC.md, SPEC-v2.md or any later one) is approved only after a human has read it and said so.

- Never mark a specification as reviewed or approved, and never remove a "Not reviewed" notice, on your own. Passing tests, a summary you wrote, answers to single questions or a general go-ahead are not approval.
- Before treating a specification as approved, the owner must state in the conversation that they have read the document itself. Ask if it is unclear. Record who approved it and the date in CHANGELOG.md.
- Decisions the owner gives on single points are recorded as decisions. The document stays unreviewed until they have read all of it.
- The digests in app/spec.sha256 and app/spec-v2.sha256 are part of the review lock. If you must refresh one so the app runs with an unreviewed draft, the draft keeps its "Not reviewed" notice and you tell the owner in the same reply that the digest is yours, not an approval.

## No usernames in this repository

This is a hard requirement. Never write a username into any file, commit message, pull request, issue or comment of this repository: no local username, no server account name, no home directory path, no private SSH alias, no personal e-mail address and no server address. That covers the accounts on the owner's computers and on the web host, and anyone else's. The only exception is the public repository address that the labels print.

- Never introduce one proactively either: not as an example, not in a log, not to be helpful. If a name is not needed, leave it out. If the owner tells you one in conversation, it stays out of the repository.
- Commit only with a noreply address as author and committer.
- `npm test` runs tests/check_privacy.mjs, which refuses home directories, account-at-host names, e-mail addresses, network addresses and private keys in tracked files. Never weaken it to make a change pass.

- Use placeholders such as `<your-alias>` and the `SITE_HOST` variable in documents and scripts. Keep the real value outside the repository.
- Before committing, check the change for account names and absolute paths that contain one, including in pasted command output and logs.
- If one is found in the repository, tell the owner at once. Do not rewrite published history without their approval.

## The active version rules every web page

This is a hard requirement. `ACTIVE_VERSION` in caseqr/__init__.py names the active CaseQR version. Every web page, local and on the public site, shows and generates that version unless a person picks another one on the page.

- That covers the generator's starting format, the showroom labels, the scanner's example image, the order of the specification page, page text and any page added later.
- No page, script or build step may hard-code a version of its own. Read the active version from the codec: `catalog.active` in the browser, app/active.mjs in Node, `ACTIVE_VERSION` in Python.
- When the active version changes, every page must follow in the same change, and the public site is released again. Check each page in a browser before saying it is done.
- Readers always accept every version. Changing the active version is the owner's decision.
- `npm test` checks this in app/check_labels.py. Never weaken that test to make a change pass.

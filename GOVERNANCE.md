# CaseQR governance

CaseQR is a vendor-neutral draft for the long-lived identity of a physical case. Anyone may implement it under the [licence](LICENSE), including suppliers of proprietary systems. No account, registry, payment or approval from a particular vendor is required. Each issuer creates its own UUIDs. Tour assignments belong in external systems.

## Decisions

Anyone can propose a change, publish a competing implementation or report an interoperability failure. Use a specification proposal for changes to printed labels, measurements or field meanings. Include the field problem, examples, old and new reader behaviour, and alternatives considered. Discuss proposals in the project issue tracker. Use the private channel in [SECURITY.md](SECURITY.md) for sensitive reports.

The initial maintainer is [@kinglevel](https://github.com/kinglevel). Maintainers review evidence from operators and independent implementers, disclose relevant commercial interests and seek agreement. No supplier gets a veto. If agreement is missing, the maintainer records objections and reasons for accepting, revising or deferring the proposal. Contributors can reopen decisions with new evidence. Maintainer appointments and changes to these rules follow the same proposal process.

A merged change must describe compatibility, update affected fixtures and documentation, pass conformance checks and record the decision in the change log. The [binary specification](SPEC.md) controls byte meanings. The [optical experiment](optical/README.md) has its own maturity and can evolve separately.

## Maturity and compatibility

| Stage | What it means |
| --- | --- |
| Experimental | Research only. Layouts may change. The optical carrier is here. |
| Draft | Suitable for implementations and controlled trials. The v1 binary format is here. |
| Candidate | Freeze the proposed bytes for independent interoperability testing. |
| Stable | Adopt after independent readers agree on fixtures and field trials document the supported conditions. |
| Deprecated | Stop recommending new issuance. Preserve the specification, fixtures and reading guidance. |

Before promotion, publish the evidence and unresolved limitations in a proposal. A change to a released binary meaning needs a new wire version. Never silently reinterpret existing labels or reuse retired codes. Readers should report an unknown version without guessing. Preserve old fixtures and document how operators can keep the same UUID when replacing a label. A repository release number identifies a snapshot and does not change the version bits.

A future transfer to a neutral organisation would need a public proposal, a maintenance plan and continuity for existing links, signatures and identifiers.

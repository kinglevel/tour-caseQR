# Reporting a vulnerability

Use [GitHub private vulnerability reporting](https://github.com/kinglevel/tour-CaseQR/security/advisories/new) when available. If the form is unavailable, contact the repository owner privately or request a private channel from @kinglevel without posting details. Never put sensitive information or exploit details in public issues.

Include the affected revision, expected and observed behaviour, and a minimal reproduction using synthetic inputs. Remove customer identifiers, production data and credentials. The current draft on `main` is the development target. No long-term support releases have been designated.

## Trust boundaries for readers

- Treat printed labels and decoded fields as untrusted input. Anyone can photograph, copy, replace or generate a marker. A UUID identifies a claimed asset. It conveys no proof of ownership, authenticity, location or permission.
- Error correction and checksums help recover or detect damaged data. An attacker can generate a valid checksum. Validate version, lengths, checksums, reserved fields and matching identities before combining layers. Report unknown values and conflicts. Keep a partial read distinct from a verified pair.
- Never execute decoded content, follow embedded strings as commands or grant access from a scan. Escape display values and check input sizes. Keep the demo server on loopback.
- Dimensions and wheel records are declarations. Verify actual geometry, attachments, contents, weight, brake state, people and obstacles independently. A scan alone must never authorize motion or establish safe lifting, loading or stacking.
- Anyone with a compatible reader can recover the UUID, name, physical data and links. Repeated sightings can correlate movements. Keep customer names, tour routes, credentials and personal information off labels. Limit access and retention in systems recording sightings.
- Use demonstration tags in photos. Covering the printed name does not remove it from the encoded data. The separate FRONT marker is universal and cannot identify its owner.

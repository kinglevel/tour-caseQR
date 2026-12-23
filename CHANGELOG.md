# CaseQR change log

## Unreleased · first public draft

- V1 binary draft for coarse identity, fine physical details and universal orientation markers.
- Offline Python codec, deterministic vectors and an independent JavaScript check.
- Local label generator with an interactive 3D preview, exact unit conversion and printable examples.
- Experimental two-layer optical carrier and simulation tools. Detection against dark backgrounds remains a known limitation.
- Apache 2.0 licence, community review process, security guidance and launch checklist.

- Experimental v2 draft: the same record in three frames (identity 28 bytes, middle 35, near 132) so that the identity reads from further away. See [SPEC-v2.md](SPEC-v2.md) and the [three-layer carrier](optical/v2-carrier.md). The generator can emit either version. The scanner, command line and browser read both. V1 bytes, vectors and labels are unchanged, and every v1 record fits a v2 label.
- The scanner also searches for small and unevenly lit squares.
- V2 decisions by the owner, 2026-12-22: the middle and near frames carry no signature and are bound by chained checksums, and the equipment name is in the middle frame.
- SPEC-v2.md was read and approved as an experimental draft by the owner on 2026-12-22, including that the identity frame uses payload type 00 and types 01 and 10 stay undefined. A printed trial is still outstanding.
- V2 released on 2026-12-23 by decision of the owner. It is no longer marked experimental, and the generator now starts in V2. V1 stays available and every reader keeps reading V1 labels. A printed field trial of V2 is still outstanding.
- One setting, `ACTIVE_VERSION` in the codec, now decides the version of every web page: the generator's starting format, the showroom labels, the scanner example and the order of the specification page. It is 2.
- `npm test` now refuses account names, home directories, e-mail and network addresses and private keys in tracked files.

The publication preparation changes no payload bytes or UUIDs. Physical scan ranges remain unverified. No stable release has been declared.

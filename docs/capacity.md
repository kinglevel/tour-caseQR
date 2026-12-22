# Two-distance capacity study

Fine sizes below count occupied bytes including the CRC before padding to 160. Use the [v1 codec](../caseqr/__init__.py) to validate actual records. Run `python3 -m tools.capacity` to reproduce them. See the [optical simulation](../optical/README.md) for a concrete alternative grid and its limitations. Physical labels remain untested.

## Proposed field split

Each identity layer has its own six-byte `CASEQR` signature and one-byte type/version field. The coarse budget includes this header, a 16-byte UUID, four bytes for error detection, one packed department/type byte and 12 bytes for the 16-character name. Total **40 bytes**. Reserve zero for trailing padding. Reject all-padding and space-only names. A full 16-character name needs no terminator. Space has its own nonzero code. The [draft alphabet](../SPEC.md#rental-sorting) uses all 63 nonzero codes. The fine estimate assumes a one-byte length for custom keys only.

The fine layer repeats the identity so it can be checked against the coarse read. Reject conflicting identities. Use the permanent home department and intended-use name for sorting. Neither proves what is packed. Changes require replacing the printed label while keeping the UUID.

| Fine field | Bytes |
| --- | ---: |
| Prefix, UUID and error detection | 27 |
| Department and proposed object type | 1 |
| External dimensions including shared fine-layer flags | 7–19 |
| Geometry and construction codes | 2 |
| Additional body offset or top span | 2 or 6 each when present |
| Three counts for openings, wheels and links | 3 |
| Board added height, zero if unspecified | 2 or 6 |
| Base with compact board field and no body parameters | 42–54 |
| Custom department only | 1 + UTF-8 key length |
| Each opening, packed face and mechanism | 1 |
| Each wheel, flags and mounting coordinates | 7 |
| Each inline wheel definition, diameter and width | 4 |
| Symmetric block replacing four wheel records and their definition | 12 |
| Optional compatibility group | 16 |
| Each typed UUID reference | 17 |

The equipment name occupies only the coarse layer. Its length has no effect on fine capacity. With a wheel count, the calculator assumes compact fields and one shared specification unless given an inline definition count. With actual wheel records and dimensions it measures the encoded blocks together. Each extended measurement adds four bytes. Board height is still estimated at two bytes.

| Four identical wheels with lighting key and compact dimensions | Individual | Symmetric |
| --- | ---: | ---: |
| One opening, no group or links | 75 | 55 |
| Two openings, group and one link | 109 | 89 |
| Same with three links | 143 | 123 |
| Same with four links | 160 | 140 |

Whole, 1/64 and 1/100 scales share the same flags byte. Each extended axis adds four bytes. With individual positions the four-link example exactly meets the proposed 160-byte target. One extended measurement or a second wheel definition takes it to 164 bytes.

## Optical experiment

Try a 4 × 4 microcell pattern inside each coarse square. Average darkness represents one coarse bit. For each darkness level choose four distinct patterns of equal ink coverage to convey two fine bits. Reserve 25% of squares for detection, alignment and format information. Assume half the coarse bits and two thirds of the fine bits are available after error correction. These are engineering assumptions, independent of conventional QR capacity.

| Coarse grid | Coarse bytes | Fine bytes | Microcell at 100 mm active width |
| --- | ---: | ---: | ---: |
| 33 × 33 | 51 | 136 | 0.758 mm |
| 37 × 37 | 64 | 171 | 0.676 mm |
| 41 × 41 | 78 | 210 | 0.610 mm |

Start with 37 × 37 and a 160-byte fine target. The compact four-link example with individual positions exactly fills that target. Larger grids shrink the coarse squares at fixed print size. Compare 60, 100 and 150 mm active widths on real printers. At each distance record projected pixels per square, correct reads, missed reads and false identities under motion, glare, tilt and wear. Check that fine patterns remain distinguishable after printing and preserve coarse contrast when blurred.

[Chou and Wang](https://www.mdpi.com/1424-8220/24/10/3055) used equal QR versions and error correction levels for both messages. Their demonstration does not establish capacity or range for this asymmetric design.

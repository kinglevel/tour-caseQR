# CaseQR v2 binary specification

**Experimental draft. Read and approved by the owner on 2026-12-22. Not yet printed and tested on cases, so do not issue permanent labels with it.** This document defines the decoded bytes of version 2. [SPEC.md](SPEC.md) remains the normative reference for version 1 and for every field encoding that version 2 reuses. MUST, SHOULD and MAY indicate requirements, recommendations and permissions.

Version 2 carries the same record as version 1. It changes how the record is split into frames, so that the identity can be read from further away than the rest. No field gains or loses meaning. Optical patterns and error correction outside these bytes are out of scope. The [experimental carrier](optical/v2-carrier.md) is described separately.

## Compatibility

- A version 2 reader MUST also read version 1 identity labels and orientation markers. Version 1 labels stay valid and need no reprint.
- A version 1 reader meets an identity frame with version 2 in its header. It reports an unsupported version and interprets nothing, as SPEC.md requires.
- Version 2 defines no orientation marker. Keep using the version 1 markers.
- A reprint in version 2 keeps the UUID of the object.

## Frame contract

All offsets start at zero. All integers are unsigned and big-endian. Unassigned codes and nonzero reserved bits are invalid. No frame has a length prefix.

| Frame | Bytes including CRC | Data before CRC | Contents | Intended reading distance |
| --- | ---: | --- | --- | --- |
| Identity | 28 | 0–23 | Signature, version, UUID, department, object type | Furthest |
| Middle | 35 | 0–30 | Equipment name, external dimensions | Medium |
| Near | 132 | 0–127 | Every other field | Close |

Every frame ends with CRC-32/ISO-HDLC as defined in SPEC.md, four bytes, most significant first. The checksum of a later frame also covers the data of the frames before it:

| Frame | CRC input, in order |
| --- | --- |
| Identity | Identity bytes 0–23 |
| Middle | Identity bytes 0–23, then middle bytes 0–30 |
| Near | Identity bytes 0–23, then middle bytes 0–30, then near bytes 0–127 |

Only the stored bytes are printed. The earlier frames are fed to the checksum and not repeated. A middle or near frame therefore verifies only together with the identity frame of the same label, and a near frame only together with that label's middle frame. The checksum detects accidental damage. It does not authenticate a marker.

## Identity frame

| Offset | Bytes | Contents |
| ---: | ---: | --- |
| 0 | 6 | Literal ASCII `CASEQR` (hex `43 41 53 45 51 52`) |
| 6 | 1 | Type and version byte `02`: payload type 00, version 2 |
| 7 | 16 | Physical object UUID |
| 23 | 1 | Department in bits 7–4 and object type in bits 3–0 |
| 24 | 4 | CRC |

The signature, the type and version byte, the UUID rules and the department and object type codes are those of SPEC.md. The identity frame is the only version 2 frame with a header. Type and version bytes `42`, `82` and `C2` are invalid.

This frame alone identifies the object, its home department and its object type. For department code 15 it reports “Custom” until the near frame supplies the key.

## Middle frame

| Offset | Bytes | Contents |
| ---: | ---: | --- |
| 0 | 12 | Equipment name, sixteen six-bit codes as in the SPEC.md coarse frame |
| 12 | 7–19 | Dimensions field of the SPEC.md fine frame: shared flags, width, depth, height |
| after | to offset 31 | Padding, all zero bytes |
| 31 | 4 | CRC |

The name rules of SPEC.md apply unchanged. The shared flags byte keeps all its meanings, including the unit system, the precision shared by every length in the near frame and the symmetric wheel placement bit.

## Near frame

Consume the following fields in order from offset 0. Each field is encoded exactly as in the SPEC.md fine frame.

| Field | Bytes | Rule |
| --- | ---: | --- |
| Custom department | 1 + N or absent | Only when department = 15 |
| Body | 1–13 | Shape byte, optional bottom offset, then top span for trapezoids |
| Construction and options | 1 | |
| Counts | 3 | Opening count, wheel count, relationship count |
| Wheelboard added height | 2 or 6 | |
| Openings | 1 per opening | |
| Wheels | Variable | Individual or symmetric records |
| Compatibility group | 16 or absent | |
| Relationships | 17 per link | |
| Padding | Remaining space to offset 128 | All zero bytes |
| CRC | 4 | |

The near frame cannot be interpreted without the middle frame of the same label. Its lengths use the unit and precision in the middle frame's shared flags byte, and symmetric wheel positions are rebuilt from the width and depth there.

Every record that fits a version 1 fine frame fits these frames. The identity fields and the dimensions no longer occupy the detail frame, so the near frame has 128 bytes for the fields that share 132 bytes with the dimensions in version 1.

## Reader and writer conformance

1. Require the exact signature, type and version byte `02`, exact frame lengths and correct checksums. Stop at an unsupported version. Do not guess its fields.
2. Accept the identity frame alone. Accept the middle frame only with a verified identity frame, and the near frame only with both. Report which frames were read. An identity-only read has no name and no geometry. An identity and middle read has no body shape, wheels, openings, group or links.
3. Never combine frames from different markers. The chained checksum rejects such a combination. Never infer that two nearby objects are related.
4. Apply every field rule of SPEC.md conformance item 2. An equivalent test is to re-encode a parsed record in its original unit system and order and require all three frames to be byte-identical.
5. Encoders MUST fail if the required bytes exceed a frame. Report the required size where possible. Do not truncate names, drop links, round measurements or emit partial labels.
6. A reader MUST never report a frame whose checksum it did not verify, however plausible its bytes look.
7. The [test vectors](vectors.json) hold the three version 2 frames for each input record under `v2`, keyed like the version 1 labels.

## Printed label

A version 2 identity label prints `CASEQR V2` where a version 1 label prints `CASEQR V1`. The equipment name, home department and repository address are printed as before.

## Worked example

The first test vector is the lighting trunk named `MAC AURA`, 600 × 400 × 500 mm.

Identity frame:

```text
43 41 53 45 51 52 02
55 0e 84 00 e2 9b 41 d4 a7 16 44 66 55 44 00 00
13
03 7d bc bf
```

Middle frame. Twelve name bytes, then flags `40` (whole millimetres, symmetric wheels) and `0258`, `0190`, `01f4`, twelve zero bytes of padding and the CRC:

```text
34 10 e5 05 54 81 00 00 00 00 00 00
40 02 58 01 90 01 f4
00 00 00 00 00 00 00 00 00 00 00 00
e5 7a 82 00
```

The near frame starts `21 00 7d` (cuboid with a 125 mm bottom offset), `01` (trunk), counts `01 04 00`, added height `00 00`, opening `2a` and a twelve-byte symmetric wheel block. Zero padding follows to offset 128, then CRC `12 ae 66 d5`.

## Decisions

Decided by the owner on 2026-12-22:

- Only the identity frame begins with the signature. SPEC.md says every payload does. In version 2 the middle and near frames depend on the identity frame through their checksums instead, which saves seven bytes in each.
- The equipment name is in the middle frame. A read at the greatest distance gives UUID, department and object type without the name.
- Version 2 uses payload type 00 for its identity frame and leaves types 01 and 10 undefined.

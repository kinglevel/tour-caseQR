# CaseQR v1 binary specification

**Draft for interoperability testing.** This document defines the decoded bytes. It is the normative reference for this draft. MUST, SHOULD and MAY indicate requirements, recommendations and permissions. Layout descriptions are required unless explicitly optional. V1 is still under review. Do not assume compatibility with earlier experimental labels bearing version 1.

A physical case carries one or more copies of a two-layer identity marker plus a separate universal FRONT marker. Each tagged accessory has its own identity. The same bytes must be usable offline by independent implementations. Optical patterns, camera selection, error correction outside these bytes and recognition algorithms are out of scope. See the [operator guide](docs/operator-guide.md) for printing and pairing.

## Frame contract

All offsets start at zero. All integers are unsigned and big-endian. Bit 0 is the least significant bit in a byte. Concatenate fields without alignment gaps. Unassigned codes and nonzero reserved bits are invalid. No frame has a length prefix. The tag determines its size.

| Frame | Tag at offset 6 | Bytes including CRC | Data before CRC |
| --- | --- | ---: | --- |
| Coarse | `01` | 40 | 0–35 |
| Fine | `41` | 160 | 0–155 |
| Orientation | `81` | 12 | 0–7 |

Every frame ends with CRC-32/ISO-HDLC over all preceding bytes including the header and any padding. Use polynomial 0x04C11DB7, initial value 0xFFFFFFFF, reflected input and output and final XOR 0xFFFFFFFF. The check value for ASCII `123456789` is 0xCBF43926. Write the four result bytes most significant first. This detects accidental damage. It does not authenticate a marker.

## Specification version

Every QR payload must include the specification version used to encode it. This applies to case and accessory identity labels and universal orientation markers. The version identifies the format and is independent of the object UUID.

### Mandatory format signature

Coarse, fine and universal orientation payloads MUST each begin with ASCII `CASEQR` (hex `43 41 53 45 51 52`), then one packed type and version byte. The signature is a search term for the [intended specification repository](https://github.com/kinglevel/tour-caseQR). It does not resolve a URL or make a custom optical pattern readable by itself. A reader must first locate and demodulate the marker. Readers should report an unknown version without interpreting its fields. Offline decoding must not depend on fetching a document.

Bits 7–6 identify the payload. Bits 5–0 hold the version number (0–63). This draft accepts only version 1. Reject the reserved type and unsupported versions before interpreting the body.

| High bits | Payload | Version 1 header (hex) |
| --- | --- | --- |
| 00 | Coarse identity | `43 41 53 45 51 52 01` |
| 01 | Fine detail | `43 41 53 45 51 52 41` |
| 10 | Universal orientation | `43 41 53 45 51 52 81` |
| 11 | Reserved | Invalid |

The [header codec](caseqr/header.py) returns the payload type, version and remaining bytes. It does not validate the body. Verify integrity and matching identity UUIDs before combining coarse and fine reads. Universal orientation markers have no UUID. Earlier draft fine headers ending in `01` must be regenerated.

## Common identity fields

| Offset | Bytes | Contents |
| ---: | ---: | --- |
| 0 | 6 | Literal ASCII `CASEQR` |
| 6 | 1 | Tag |
| 7 | 16 | Physical object UUID |
| 23 | 1 | Department in bits 7–4 and object type in bits 3–0 |

All UUID fields use [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562.html) octet order. Remove hyphens from the hexadecimal spelling and decode pairs left to right. Never swap GUID fields. Reject all-zero and all-one UUIDs. New issuers SHOULD generate random UUIDv4 identifiers locally. A reprint keeps the physical UUID. Copies of the same label carry the same data. The UUID identifies the shell independently of name, contents and assignment.

## Coarse frame

Append exactly 12 bytes of name at offsets 24–35, followed by the CRC at 36–39. Map each character to its one-based position in the alphabet below. Append zero codes on the right until there are 16 six-bit codes. Concatenate codes in reading order, most significant bit first. Split the resulting 96 bits into 12 bytes. Reject nonzero codes after padding. Preserve spaces, including trailing spaces. A name of exactly 16 characters has no padding.

## Rental sorting

Every tagged object, including accessories, MUST have a permanent home department. The mandatory equipment name describes the object’s intended use, such as `MAC AURA` or `DMX CABLE`. Both support sorting empty and loaded cases. Temporary assignments and current contents do not change either field. Use the UUID to distinguish individual cases with identical names.

Follow [EventColoring department and flightcase rules](https://github.com/kinglevel/tour-EventColoring/blob/e78deeba6f8c14fb29110b3c0039e13a0b4199c1/colour/department.md). Use its department keys: `lighting`, `rigging`, `video`, `audio`, `power` (power and data), `staging`, `sfx`, `scenic`, `site`. These are defaults. Operators MAY create custom department keys such as `props` or `carpentry` without registration or an EventColoring update. Readers MUST display, sort by and preserve unfamiliar keys when reprinting, even offline. If no colour is configured, show the department in text alone. A later palette can assign a colour to the same key without reprinting the code.

Encode the home department independently of colour. Readers must never require colour recognition. Bundle the [colour sets](caseqr/department-sets.json) locally. Use one complete set per show, defaulting to standard. Scenic and site have no default colour. A show may use colour for departments or destinations, never both. If colours indicate destinations, keep destination markings separate and print the home department without a colour accent. Changing the show palette leaves the encoded identity unchanged.

Every identity label MUST encode exactly one equipment name in the coarse layer, including labels for lids, wheelboards and other accessories. Tagging a wheelboard remains optional. Universal orientation markers have no equipment name. Names MUST contain 1–16 characters, including at least one non-space character. Close scans read that same field. The fine layer carries no separate name. Reject overlong names without truncation. Only uppercase ASCII letters, digits, spaces and selected ASCII punctuation are allowed. Reject unsupported characters without silently transliterating them. This restriction applies only to equipment names. Custom department keys retain UTF-8 support.

Draft v1 six-bit mapping in code order, with zero reserved for padding and space at code 37:

```text
ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -./_+&():,#%'!?@[]=*<>;^~$
```

Code zero is never a printable character.

### Four-bit department field

Both layers carry the same four-bit value. Generators MUST reject missing or blank departments. Reserve code 0 for an explicit `UNSPECIFIED` selection when the home department cannot be assigned. Never default to code 0. Codes 1–9 use EventColoring keys. Codes 10–14 are CaseQR additions. These numeric assignments belong to CaseQR.

| Code | Home department |
| ---: | --- |
| 0 | Unspecified |
| 1 | `lighting` |
| 2 | `audio` |
| 3 | `video` |
| 4 | `rigging` |
| 5 | `power` |
| 6 | `staging` |
| 7 | `sfx` |
| 8 | `scenic` |
| 9 | `site` |
| 10 | `backline` |
| 11 | `broadcast` |
| 12 | `automation` |
| 13 | `wardrobe` |
| 14 | `catering` |
| 15 | Custom |

For code 15, the fine layer MUST include a nonempty UTF-8 key. A coarse-only reader reports “Custom” until the key is available. Different custom departments share code 15 and must not be assumed to match. Codes 0–14 carry no department text.

### Four-bit object type

Both identity layers carry a broad object type for sorting. Use the most specific applicable type, with roadcase as the general case category. The fine layer still describes construction and openings independently.

| Code | Object type |
| ---: | --- |
| 0 | Unspecified |
| 1 | Roadcase |
| 2 | Rack |
| 3 | Trunk |
| 4 | Drawer case |
| 5 | Wheelboard |
| 6 | Dolly |
| 7 | Lid |
| 8 | Pallet |
| 9 | Transport cart |
| 10 | Softbag |
| 11–14 | Reserved |
| 15 | Custom |

A lighting trunk is `0x13`.

## Fine frame

Start with the common identity fields. From offset 24 consume the following fields in order. The first 156 bytes are the complete data budget. The CRC occupies bytes 156–159. The smallest record uses 42 bytes including CRC before padding.

| Field | Bytes | Rule |
| --- | ---: | --- |
| Custom department | 1 + N or absent | Only when department = 15. One byte N followed by N UTF-8 bytes |
| Dimensions | 7–19 | Shared flags, width, depth, height |
| Body | 1–13 | Shape byte, optional bottom offset, then top span for trapezoids |
| Construction and options | 1 | See below |
| Counts | 3 | Opening count, wheel count, relationship count, one byte each |
| Wheelboard added height | 2 or 6 | Always present. Zero means unknown or undeclared |
| Openings | 1 per opening | In input order |
| Wheels | Variable | Individual or symmetric records |
| Compatibility group | 16 or absent | Exactly one UUID when bit 4 is set |
| Relationships | 17 per link | Type byte followed by target UUID in input order |
| Padding | Remaining space to offset 156 | All zero bytes. Determine the end from counts and flags, never by trimming zeros |
| CRC | 4 | Includes the padding |

A custom key contains 1–255 UTF-8 bytes, subject to the overall budget. Use valid UTF-8 without a BOM. Require at least one non-space character. Permit U+0020 and Unicode letters, marks, numbers, punctuation and symbols. Compare case-sensitively without normalization. Use the predefined code for an exact match to a predefined key or `UNSPECIFIED`. The string `custom` as a department key has no special meaning. A coarse-only read of 15 cannot recover the key.

### Construction and supports

Bits 0–3 describe construction independently of the object type. Codes are 0 unspecified, 1 trunk, 2 rack, 3 drawer, 4 clamshell, 5 lift-off, 15 custom. Codes 6–14 are reserved. Custom construction and custom object type carry no additional string.

| Bit | Meaning when set |
| ---: | --- |
| 4 | Group UUID present |
| 5 | A matching removable wheelboard exists, with or without a UUID |
| 6 | Added height uses the extended length representation |
| 7 | Reserved |

With bit 5 clear, added height must be zero and no wheelboard link may appear. With bit 5 set, positive added height is the increase in overall height when mounted, including nesting effects. Zero does not assert zero clearance. The case envelope excludes removable boards and dollies. The wheel list describes wheels attached to the encoded object. An untagged board has no separate wheel record in this draft. Do not infer the current assembly, footprint or attachment state from any declaration.

### Relationships

Each link names the role of the target relative to the source. 1 = wheelboard, 2 = dolly, 3 = lid, 4 = parent object, 5 = companion. Other codes are reserved. For example, a trunk can link to its board with 1 and the board can link back with 4. A reverse link is optional. Only compare reciprocal links when records for both objects are available.

Reject duplicate (role, UUID) pairs, self-links and use of the group UUID as an object UUID in the same record. A group is independent of every asset. Repeated links to different parents are valid. A matching group denotes compatibility only.

## Measurement convention

Use a closed case with its normal transport lids fitted and handles stowed. Include protruding hardware. Facing FRONT, measure X to the right, Y towards the rear and Z upwards from the front-left-bottom corner of the bounding box. This origin need not touch the object.

Keep the case's coordinate system fixed when placing it on a separate support. Describe the assembled load independently. See [research and worked examples](docs/research.md) for the reasoning and unresolved details.

### Imperial and metric input

Generators MUST accept metric and imperial dimensions and preserve their exact numerical values, without rounding or truncation. The [offline reference converter](caseqr/dimensions.py) accepts explicit units (`mm`, `cm`, `m`, `in`, `ft`, `yd`), decimals with a point or comma, fractional inches and combined feet and inches. Do not use thousands separators.

```sh
python3 caseqr/dimensions.py "19 1/2 in" "600 mm" "2 ft 1 1/2 in" --system metric
# 495.3 × 600 × 647.7 mm
# 7 bytes: 20c17aea60fd02
```

Use [NIST international length definitions](https://www.nist.gov/system/files/documents/2025/12/23/2026_NIST_HB133_AppendixE-20251222.pdf#page=22) with exactly 25.4 mm per inch and 304.8 mm per foot. Preserve fractional results exactly, including nonterminating fractions. One unit system applies to all lengths in the fine layer, including the case, wheels, removable supports and mounting coordinates. Use millimetres for metric or inches for imperial. For mixed operator inputs, require an explicit output system and convert exactly before encoding. The reference tool infers the system for uniform input.

### Draft fine-layer dimension field

The shared fine-layer flags byte precedes width, depth and height. Bit 0 selects metric (0) or imperial (1). Bits 1–3 indicate extended width, depth and height respectively. Bits 4–5 select the shared precision (00 whole units, 01 sixty-fourths, 10 hundredths, 11 reserved). Bit 6 selects symmetric wheel placement. Bit 7 must be zero. All integers are unsigned, big-endian.

Select one scale for all lengths in the fine layer, including wheel measurements and mounting coordinates. Try 1, 64 and 100 in that order. Minimize the number of extended fields, keeping the first scale on ties. Use exact arithmetic throughout.

- If the base-unit value multiplied by the scale is an integer from 0 through 65535, encode that integer in two bytes. External spans must be positive. Coordinates may be zero.
- Otherwise encode the original unscaled fraction in lowest terms with a four-byte numerator and two-byte denominator. Reject overflow without rounding.
- A decoder divides compact values by the scale. Extended fractions are already in the selected base unit.

The reference encoder accepts additional measurements through `extra_lengths` for scale selection. It emits only the shared flags and external dimensions. The wheel codec reuses that scale and signals its own extended fields. Readers of the earlier draft require a format version change before interpreting these bits.

### Shared wheel specifications

Mounting X, Y and Z identify the mounting plate centre in the case frame, using the swivel axis at the mounting plane for swivel wheels. All coordinates must lie inside or on the envelope. Diameter and width must be positive. The [wheel codec](caseqr/wheels.py) stores a specification on its first appearance. Wheels share it when diameter, width and fixed/swivel type match exactly after conversion. Mounting X, Y, Z and brake availability belong to each wheel. A brake flag records hardware only.

Preserve input order. Use a reference whenever the specification already has an index. The enclosing fine layer supplies the wheel count. Each record starts with one flags byte followed by X, Y, Z. Bits are numbered from zero at the least significant bit.

| Bits | Inline definition (bit 7 clear) | Reference (bit 7 set) |
| --- | --- | --- |
| 0 | Brake fitted | Brake fitted |
| 1–3 | Extended X, Y, Z | Extended X, Y, Z |
| 4–5 | Extended diameter, width | Part of index |
| 6 | Swivel if set, fixed otherwise | Part of index |

An inline record appends diameter and width after the coordinates. A reference uses bits 4–6 as a zero-based index into the first eight definitions in this wheel block. Later types can still be written inline. References cannot point forward or across objects. This eight-entry limit is a draft encoding choice.

Use the shared fine-layer unit and precision. Count each stored measurement once when choosing precision. In the individual layout, four matching wheels with compact fields use 32 bytes (11 + 3 × 7), even when only two have brakes. The same four wheels with four different specifications use 44 bytes. Both totals exclude the enclosing count.

### Symmetric four-wheel placement

Set dimension bit 6 if and only if four wheels share diameter, width, fixed/swivel type and mounting height, with exactly one mount at each mirrored corner. Brake availability may differ. Test symmetry exactly in the chosen unit. Any mismatch uses individual records.

For width W and depth D, store the front-left offsets x, y and common z once. Require 0 ≤ x < W/2 and 0 ≤ y < D/2. Reconstruct the four positions in this order:

| Index | Corner | Position |
| --- | --- | --- |
| 0 | Front left | x, y, z |
| 1 | Front right | W − x, y, z |
| 2 | Rear left | x, D − y, z |
| 3 | Rear right | W − x, D − y, z |

Write one inline record using the front-left coordinates and the brake flag of the first **input** wheel. Append one byte. Its low five bits encode the zero-based lexicographic rank of the input corner permutation (0–23). Bits 5–7 encode brakes for the second through fourth input wheels respectively. Reject ranks 24–31 or a count other than four. Only stored lengths influence precision selection.

This block costs 12 bytes with compact fields. Each extended length adds four bytes. A 600 × 400 mm base with 50 × 40 mm offsets reconstructs mounts at (50, 40), (550, 40), (50, 360) and (550, 360) mm.

## Body geometry

[Reference codec](caseqr/geometry.py) · [MVR and GDTF interoperability](docs/mvr-gdtf.md)

The fine layer reserves one byte for the primitive. Bits 0–2 identify the shape and bits 3–4 select a direction. The closed transport envelope remains the outer bound. For shaped bodies, the base starts at Z = 0 unless an explicit bottom offset is present. The top is at the envelope height. Do not infer the base from wheel diameter.

| Code | Primitive | Direction values in order from zero |
| --- | --- | --- |
| 0 | Custom, bounding envelope only | None |
| 1 | Cuboid | None |
| 2 | Circular cylinder | Axis X, Y, Z. The transverse spans must match. |
| 3 | Trapezoidal prism | Taper along X or Y. Centre the narrower top span on the base. |
| 4 | Wedge | High edge at left, right, front or rear. Slope linearly to the opposite base edge. |

Bit 5 adds a positive bottom offset below the body. The trapezoid also requires a positive top span smaller than its base span. Encode the offset first when present, then the top span. Bits 6 and 7 respectively mark extended fields. The bottom offset must be less than the envelope height. Both measurements use the shared scale. Reject unused directions, reserved shape codes and flags for absent fields. Custom uses a zero byte and supplies no solid model.

Use custom when the shape cannot describe the body accurately, including significant lateral overhangs. A primitive is a planning approximation and does not establish a safe gripping surface.

## Opening mechanisms

The fine layer stores a one-byte count followed by one byte per opening. Record each opening independently, including multiple drawers on the same face. Preserve order and repeated records. Zero records means no openings are described.

| Bits | Meaning |
| --- | --- |
| 0–2 | Mechanism from the table below |
| 3–5 | Face code shared with orientation markers (1–6) |
| 6–7 | Reserved, both zero |

| Code | Mechanism |
| ---: | --- |
| 0 | Unspecified |
| 1 | Removable lid |
| 2 | Hinged lid |
| 3 | Lift-off shell |
| 4 | Sliding panel |
| 5 | Drawer |
| 6 | Folding door |
| 7 | Custom |

Use unspecified for an unknown mechanism and custom for a known mechanism outside this list. The record describes construction. It conveys neither current open/closed state nor clearance for movement.

For a rack with removable front and rear lids and a hinged top, the count is `03` and the [opening records](caseqr/openings.py) are `09 11 2A` in hexadecimal.

## Universal orientation markers

Each face has one reusable 12-byte payload. FRONT is required on cases. The other five markers are optional. No UUID, name, department or geometry is present. Associate a detected face with a case using the observed scene. A face marker alone cannot identify its owner.

Markers identify the mounted face only. No directional arrow is required. Operators may rotate a marker freely on its designated face. Readers MUST NOT infer which way is up from sticker rotation. If the scene does not establish upright orientation, report it as unknown.

The draft uses the seven-byte orientation header, one face byte at offset 7 (1 FRONT, 2 REAR, 3 LEFT, 4 RIGHT, 5 TOP, 6 BOTTOM) and a four-byte CRC-32/ISO-HDLC over the first eight bytes, stored most significant byte first. Reject invalid lengths, headers, checksums and unknown faces. The checksum detects accidental damage and does not authenticate a label.

| Face | Outward direction | Complete v1 payload in hexadecimal |
| --- | --- | --- |
| FRONT | −Y | `43 41 53 45 51 52 81 01 73 53 C2 4F` |
| REAR | +Y | `43 41 53 45 51 52 81 02 EA 5A 93 F5` |
| LEFT | −X | `43 41 53 45 51 52 81 03 9D 5D A3 63` |
| RIGHT | +X | `43 41 53 45 51 52 81 04 03 39 36 C0` |
| TOP | +Z | `43 41 53 45 51 52 81 05 74 3E 06 56` |
| BOTTOM | −Z | `43 41 53 45 51 52 81 06 ED 37 57 EC` |

Run `python3 -m tools.orientation` to reproduce the vectors with the [reference codec](caseqr/orientation.py). A reader can map the signature locally to `kinglevel/tour-caseQR` for later lookup. The marker contains no URL and requires no network connection.

## Reader and writer conformance

1. Require the exact signature, supported version, recognized type, exact length and correct CRC. Stop at an unsupported version. Do not guess its fields.
2. Bound every read by the end of the data area. Reject invalid UTF-8, overflow, unassigned values, impossible lengths, invalid references, noncanonical field encodings and nonzero padding. Validate the precision choice over the complete stored record. An equivalent test is to re-encode a valid parsed record in its original unit system and order and require byte equality.
3. Accept either identity layer independently. A coarse read alone has no geometry. A fine read alone has no name. To combine, require two valid layers from the same marker and identical bytes 7–23. Reject a conflicting pair. Never infer that two nearby objects are related.
4. Encoders MUST fail if the required bytes exceed a field or frame limit. Report the required size where possible. Do not silently truncate names, drop links, round measurements or emit partial frames.
5. The [test vectors](vectors.json) provide input records and complete lowercase hexadecimal frames. The input JSON is a test fixture format, not a second wire format. Wheel arrays are diameter, width, swivel, X, Y, Z, brake. Opening pairs are numeric face and mechanism. Unspecified optional fields use no group, no links, no board, no wheels, no openings, unspecified construction and bounding-only shape. A missing unit selection is inferred only for uniform inputs.

### Worked coarse example

The first test vector is a lighting trunk named `MAC AURA`. The class byte is 0x13. The name occupies exactly twelve bytes.

```text
43 41 53 45 51 52 01
55 0e 84 00 e2 9b 41 d4 a7 16 44 66 55 44 00 00
13
34 10 e5 05 54 81 00 00 00 00 00 00
8b 2d ad fb
```

For the corresponding fine frame, offset 24 is 0x40 (whole millimetres, symmetric). The next six bytes are 0x0258, 0x0190 and 0x01F4 for 600 × 400 × 500 mm. Shape 0x21 adds a 125 mm bottom offset. Construction 0x01 is a trunk. The counts are 1, 4 and 0. The wheelboard field is zero and opening 0x2A is a hinged top. A twelve-byte wheel block follows, then zero padding and CRC.

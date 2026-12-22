# Recognizing a CaseQR marker

[CaseQR](https://github.com/kinglevel/tour-caseQR) · [Binary specification](../SPEC.md) · [Example images and decoded data](../examples/) · [Agent summary](../llms.txt)

**Have a photo?** Try the [local scanner](operator-guide.md#scan-a-label) or run `npm run decode -- photo.jpg` from an installed checkout. The scanner can return a coarse identity when the full physical record cannot be read.

## What am I looking at?

A CaseQR identity marker has a continuous black perimeter. Just inside, look for a long black L at one corner and shorter tabs near the other corners. Zoom in on the centre. Each cell has a black or white background with a contrasting dot in one of four corners. This gives eight patterns. The background carries identity at lower resolution. Resolving the dots adds the physical description.

<img src="../examples/trunk.png" width="300" alt="CaseQR square with long upper-left finder and repeated contrasting corner dots">

This is the experimental corner-dot carrier used by the showroom. A standard QR reader may return nothing. The separate FRONT, REAR, LEFT, RIGHT, TOP and BOTTOM stickers use conventional QR byte mode. They indicate a face and contain no asset identity.

## From pixels to bits

1. **Find the perimeter.** Crop away nearby text and other labels, leaving a little white space. Rectify the four outer black corners to a square. The black frame spans 37 × 37 cells. Exclude the exterior white margin from that count. Dark case surfaces can confuse the [contour detector](../optical/README.md#dark-backgrounds).
2. **Orient the grid.** Start with the long L at the upper left. Try all four quarter turns if uncertain. Remove the black perimeter and the next two rows or columns on each side, including the finder tabs. This leaves 31 × 31 cells.
3. **Read in order.** Take 960 cells left to right across each row, starting at the upper left. Skip the solid black final cell. Bytes cross row boundaries. Never pad at the end of a row.
4. **Separate the streams.** For coarse data use the centre colour or majority colour of the cell. For fine data divide the cell into 3 × 3 squares and choose the corner most different from the background. The first fine bit selects the row and the second selects the column. Pack each stream most significant bit first.

![Eight magnified MAC AURA cells. Background black or white selects coarse 0 or 1. Top left, top right, bottom left and bottom right dots encode 00, 01, 10 and 11.](../examples/cells.svg)

For example, a **white cell with a black bottom-left dot** contributes `1` to the coarse stream and `10` to the fine stream. Keep those streams separate. Packing three bits per cell into one stream obscures both signatures.

## Confirm the signature

On a clean upright marker, the first 56 coarse cells and first 28 fine cells give these seven-byte headers before error correction.

| Stream | Header in hex | Encoded bytes | Recovered bytes |
| --- | --- | ---: | ---: |
| Coarse | `43 41 53 45 51 52 01` | 120 | 40 |
| Fine | `43 41 53 45 51 52 41` | 240 | 160 |

The first six bytes spell `CASEQR`. The final byte combines type and version. The first eight coarse bits are `01000011`, ASCII **C**. A damaged signature may still be recoverable.

Decode each stream as one Reed–Solomon block with 80 parity bytes. The [reference implementation](../optical/probe.py) uses `reedsolo.RSCodec(80)` with GF(256), primitive polynomial `0x11d`, generator 2 and first consecutive root 0. Check the [frame contract](../SPEC.md#frame-contract), including the big-endian CRC-32/ISO-HDLC. Require matching UUID and department/type byte at offsets 7–23 inclusive before combining layers. Use [decode_pair](../caseqr/__init__.py) for the complete validation.

If only coarse data survives, report the identity separately. A custom department code needs the fine layer to recover the text. Leave unreadable dimensions unknown. A copied marker can pass every check. See [security limits](../SECURITY.md).

## Version 2 labels

A label printed **CASEQR V2** has the same perimeter and long L around a different grid. Its cells are larger, with a small 2 × 2 block in one corner and single dots along two edges.

<img src="../examples/trunk-v2.png" width="300" alt="CaseQR version 2 square with large cells, a small block in each cell and single dots at the cell edges">

1. Rectify the perimeter to 118 × 118 atoms and put the long L at the upper left. Remove 9 atoms on each side. This leaves 100 × 100 atoms in 20 × 20 cells.
2. Read the colour at the centre of each cell, left to right, then top to bottom. Pack white as 1, most significant bit first. The first 56 cells give `43 41 53 45 51 52 02`: `CASEQR` and the version 2 identity byte.
3. Those 400 bits are one Reed–Solomon block with 22 parity bytes. It recovers the 28-byte identity frame: UUID, department and object type.
4. The name and dimensions are in the 2 × 2 blocks, and the remaining fields in the single dots. Both are whitened. Follow the [carrier mapping](../optical/v2-carrier.md) and the [version 2 draft](../SPEC-v2.md).

The scanner and `tools.recognition --read` accept both versions. Try `examples/trunk-v2.png`. It decodes to the same record as `examples/trunk.png`.

## Try a complete read offline

From the repository root, install the optical dependencies once using Python 3.12. On Windows substitute `.venv/Scripts/python.exe` for `.venv/bin/python`. If you already ran the showroom setup, skip the first two commands.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r optical/requirements.txt
.venv/bin/python -m tools.recognition --read examples/trunk.png
```

Expect **MAC AURA**, UUID `550e8400-e29b-41d4-a716-446655440000`, a lighting trunk measuring 600 × 400 × 500 mm. Compare the [complete output](../examples/trunk.json), including the hinged top and four wheel records.

Replace the image path with a photo containing one identity square to try a field read. This command requires both layers. An unsuccessful read does not rule out CaseQR. Try a tighter crop or a sharper image. The [optical lab](../optical/) also contains synthetic stress fixtures with random filler. Use the [reference examples](../examples/) for actual asset decoding.

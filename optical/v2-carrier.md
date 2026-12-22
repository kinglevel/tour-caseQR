# Three-layer carrier for CaseQR v2

[Reference implementation](layered.py) · [Binary frames](../SPEC-v2.md) · [Simulations behind the design](v2-study.md)

**Experimental.** This carrier prints the three [version 2 frames](../SPEC-v2.md) in one square so that the identity reads from furthest away. It keeps the black perimeter, white band and corner finder of the version 1 carrier. It has been simulated and photographed on a screen. It has not been printed and tested on cases.

## Geometry

The square is 118 × 118 atoms. An atom is the smallest printed square.

| Region | Atoms | Contents |
| --- | --- | --- |
| Perimeter | 3 on each side | Solid black |
| Band | the next 6 on each side | White, with the finder |
| Data | 100 × 100 | 20 × 20 cells of 5 × 5 atoms |

The finder is the version 1 finder at the same atom positions. With the long L at the upper left, the L covers rows 3–5 of columns 3–26 and columns 3–5 of rows 3–26, counted from zero at the outer edge. Each of the other three corners has two tabs: the same shape turned by a quarter, half and three-quarter turn, covering rows 3–5 of columns 9–17 and columns 3–5 of rows 9–17. Allow white space outside the perimeter. The generator adds one atom.

At 200 mm overall width with that margin, an atom is 1.67 mm and a cell is 8.3 mm.

## Cells

Number the cells 0–399 left to right, then top to bottom, with the long L at the upper left. Inside a cell, rows and columns count from zero at its upper left.

| Layer | Atoms in each cell | Bits per cell | Bit index |
| --- | --- | ---: | --- |
| Far | the 17 atoms not listed below | 1 | cell |
| Middle | the 2 × 2 block at rows 0–1, columns 0–1 | 1 | cell |
| Near | (0, 4), (4, 0), (4, 4), (4, 2) as row, column | 4 | 4 × cell + position in this list |

Black is 0 and white is 1. All atoms of one far cell or one middle block have the same colour.

## Bits

Each frame is one Reed–Solomon block over GF(256) with primitive polynomial `0x11d`, generator 2 and first consecutive root 0, as produced by `reedsolo.RSCodec`. The parity bytes follow the frame. Write the bytes most significant bit first.

| Layer | Frame | Frame bytes | Parity bytes | Bits |
| --- | --- | ---: | ---: | ---: |
| Far | Identity | 28 | 22 | 400 |
| Middle | Middle | 35 | 15 | 400 |
| Near | Near | 132 | 68 | 1,600 |

The far layer is printed as it is. Its first 56 cells therefore spell `43 41 53 45 51 52 02`, ASCII `CASEQR` and the version 2 identity byte, on every label.

The middle and near layers are whitened, because their frames end in zero padding that would otherwise print as solid areas. XOR each bit with the output of a 16-bit shift register. For each bit in order: output the lowest bit of the state, shift the state right by one, then XOR the state with `0xB400` if the output was one. The middle layer starts from state `0x4D49` and the near layer from `0x4E45`. The first sixteen middle outputs pack to `92 A6` and the first sixteen near outputs to `A2 61`.

## Reading

1. Find the perimeter and rectify it to 118 × 118 atoms. Try the quarter turn whose finder positions are darkest first.
2. Read the far bits from the cell colour. A reader knows the first seven bytes, so it can fix those 56 bits before error correction. Decode, then require the signature, the identity byte `02` and the checksum.
3. Read the middle bits, remove the whitening, decode and check the chained checksum against the identity frame. Then do the same for the near layer against both.
4. Report the frames that verified and nothing else. A middle or near frame that fails its checksum is absent, not approximate.

The reference reader adds three things that matter at distance and in poor exposure. None changes the printed label.

- **Soft decoding.** For the far and middle layers it ranks bits by confidence, finds the single most likely codeword and then checks its CRC. It never picks among several candidates by CRC.
- **Surroundings.** Blur and overexposure pull a small mark toward its neighbours. Middle and near marks are grouped by how much white touches them in the layers already decoded, and each group is split into its own dark and light clusters.
- **Neighbour suppression.** It also tries each layer after subtracting a fraction of the four neighbouring values.

## What to expect

[v2_range.py](v2_range.py) renders real records on both printed carriers with the camera model of the [study](v2-study.md) and reads them with the readers the scanner uses. [Results](v2_range.csv) for 30 trials per condition, as the smallest width of the black square in pixels at which every trial read:

| Frame | Flat | Tilted | Motion blur | 48 MP phone still | Overexposed still |
| --- | ---: | ---: | ---: | ---: | ---: |
| Version 1 identity | 58 | 76 | 120 | 120 | 444 |
| Version 2 identity | 38 | 44 | 65 | 100 or less | 222 |
| Version 2 middle | 88 | 100 | 148 | 148 | 350 |
| Version 1 fine detail | 180 | 222 | 296 | 444 | 560 |
| Version 2 near detail | 180 | 222 | 296 | 296 | not at 700 |

No wrong frame was accepted in 4,380 reads. A 200 mm label at 10 m on an iPhone 1× lens in 4K is about 44 pixels wide. Motion blur at 10 m is not solved in a single frame. Under overexposure the near layer is lost sooner than the version 1 fine layer.

The printed carrier differs from the layouts in the study in three ways: the identity frame carries the signature (28 bytes with 22 parity, where the study's main tables use 22 with 28), the middle frame is 35 bytes with 15 parity (36 with 14), and the near frame is 132 bytes with 68 parity (120 with 80) so that every version 1 record fits. The table above measures the carrier as built.

```sh
cd optical && ../.venv/bin/python -B v2_range.py > v2_range.csv
```

## Limits

- No printed trial, no dark-case trial and no field data. Screen photographs are the only camera evidence.
- The reader needs the perimeter to find the square. A broken perimeter or a dark surround can hide the label.
- A version 1 reader cannot read this carrier. A version 2 reader reads both.

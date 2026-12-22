# Would more layers extend the reading distance?

**In simulation, yes.** A separate far layer of 16 to 20 large cells per side recovered a verified identity at about half the projected size the v1 coarse layer needs. The detail layers then need a closer read than v1. These are synthetic images. No v2 label has been printed and nothing here changes the v1 carrier.

[Experiment](v2_study.py) · [Full CSV](v2_study.csv) · [v1 simulations](README.md)

## What was tested

Each candidate splits the data into three layers by priority. Every layer has its own Reed–Solomon block and CRC-32, so each one decodes or fails independently.

| Layer | Bytes | Contents assumed |
| --- | ---: | --- |
| Far | 22 | Tag, UUID, department and object type, CRC |
| Middle | 36 | Dimensions and equipment name, CRC |
| Near | 120 | Wheels, openings, groups and links, CRC |

The middle and near CRCs also cover the far UUID. A finer layer therefore cannot be combined with the wrong identity, and it does not repeat the UUID. Payloads are random test bytes. Field layouts are not defined.

All candidates keep the v1 black perimeter, white band and corner finder. The data square is divided into atoms about the size of a v1 dot (93 across in v1, 95 to 102 here).

- **Spread.** Every far cell keeps most of its atoms in the cell colour. It gives up a few fixed positions: 2 × 2 blocks for middle bits and single atoms for near bits. This is the grid-on-grid idea.
- **Window.** Far cells stay solid. The middle and near layers sit in two dense windows in opposite corners. This is the nested-code idea.
- **Far only.** A far layer alone, as an upper bound for each cell count.

| Layout | Far cells per side | Far parity bytes | Far cell area kept | Middle parity | Near parity |
| --- | ---: | ---: | ---: | ---: | ---: |
| v1 (40 and 160 bytes) | 31 | 80 | 78% | none | 80 |
| spread16 | 16 | 10 | 61% | 28 | 72 |
| spread17 | 17 | 14 | 61% | 36 | 96 |
| spread19 | 19 | 23 | 68% | 9 | 60 |
| spread20 | 20 | 28 | 68% | 14 | 80 |
| spread20m | 20 | 28 | 52% | 64 | 80 |
| window20 | 20, less two windows | 9 | 100% | 24 | 80 |
| window24 | 24, less two windows | 22 | 100% | 24 | 80 |

Three readers saw the same scenes.

- **Hard** uses ordinary Reed–Solomon decoding on thresholded cells. It tries the cell average and the cell centre, each with three strengths of neighbour suppression.
- **Soft** adds ordered-statistics decoding for the far and middle layers. It ranks bits by confidence, keeps the single most likely codeword and then checks its CRC. It never picks among several candidates by CRC.
- **Multi** averages eight independently rendered frames of the same label after rectification, then decodes as soft. It was run up to 100 pixels.

All three judge the middle and near marks of the v2 layouts against their decoded surroundings. Marks are grouped by how much white touches them in the layers already read, and each group is split into its own dark and light clusters. This was added after the screen photographs below, where blur and clipped white shifted small marks toward their neighbours.

Soft and multi work on v1 labels without any change to the print.

The camera model is the one in [probe.py](probe.py) with finer supersampling: random rotation and subpixel shift, 0.7-pixel blur and noise of five grey levels. Tilt compresses one axis to 65%. Motion adds five pixels of horizontal blur. Strap covers a band 8% of the square wide at a random position inside the perimeter. Each condition has 30 paired trials. Width is the projected black perimeter in pixels.

Two phone views were fitted to photographs of the [desktop simulator](https://github.com/kinglevel/tour-caseQR/tree/v2/desktopsimulator). **Still** is a 48 MP phone photograph: 1.4-pixel blur, so its pixels carry about half the detail of the pixels above. **Glare** adds fourfold overexposure in linear light, which clips white and widens it into black. Both use widths from 100 to 700 pixels.

## Far identity

Smallest tested width from which every larger width read at least 29 of 30. Each entry is hard / soft / multi.

| Layout | Flat | Tilted | Motion | Strap |
| --- | --- | --- | --- | --- |
| v1 | 58 / 58 / 50 | 76 / 65 / 65 | 100 / 88 / 88 | 65 / 65 / 65 |
| spread16 | 38 / 30 / 30 | 46 / 44 / 38 | 65 / 58 / 46 | never |
| spread17 | 38 / 30 / 30 | 46 / 44 / 38 | 65 / 58 / 46 | never |
| spread19 | 44 / 34 / 34 | 58 / 44 / 44 | 76 / 58 / 50 | – / 76 / 65 |
| spread20 | 44 / 34 / 34 | 58 / 44 / 44 | 76 / 58 / 50 | – / 65 / 65 |
| window20 | 44 / 34 / 30 | 50 / 46 / 44 | 76 / 65 / 50 | never |
| window24 | 44 / 38 / 38 | 58 / 50 / 46 | 88 / 76 / 58 | – / 76 / 76 |

For the [iPhone profile](README.md#iphone-distance-targets), a 200 mm marker at 10 m on the 1× lens in 4K projects to 43.78 pixels. Exact far reads out of 30 at that size, hard / soft / multi:

| Layout | Flat | Tilted | Motion |
| --- | --- | --- | --- |
| v1 | 0 / 2 / 3 | 0 / 0 / 0 | 0 / 0 / 0 |
| spread16 | 30 / 30 / 30 | 24 / 30 / 30 | 0 / 0 / 27 |
| spread17 | 30 / 30 / 30 | 20 / 30 / 30 | 0 / 1 / 26 |
| spread19 | 30 / 30 / 30 | 3 / 30 / 30 | 0 / 0 / 13 |
| spread20 | 30 / 30 / 30 | 1 / 30 / 30 | 0 / 0 / 6 |
| window20 | 30 / 30 / 30 | 8 / 27 / 30 | 0 / 0 / 12 |
| window24 | 30 / 30 / 30 | 0 / 19 / 27 | 0 / 0 / 0 |

- Every three-layer layout read a stationary label at this size. v1 did not.
- A tilted label needed soft decoding. Hard decoding alone was unreliable.
- Five pixels of motion blur defeated every single-frame read at this size. Eight combined frames recovered most reads on the 16 and 17 cell layouts only.
- The reader changes alone moved v1 from 58 to 50 pixels flat and from 100 to 88 with motion. That is a smaller gain than the far layer gives.

## Middle and near layers

Smallest reliable width with the soft reader.

| Layout | Middle flat | Middle tilted | Middle motion | Near flat | Near tilted | Near motion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 fine layer | none | none | none | 148 | 180 | 260 |
| spread16 | 88 | 120 | 148 | 180 | 222 | 296 |
| spread17 | 88 | 120 | 148 | 180 | 222 | 296 |
| spread19 | 88 | 120 | 148 | 180 | 222 | 296 |
| spread20 | 88 | 120 | 148 | 180 | 222 | 296 |
| spread20m | 88 | 120 | 148 | 180 | 222 | 296 |
| window20 | 88 | 120 | 148 | 180 | 222 | 350 |
| window24 | 88 | 148 | 148 | 180 | 222 | 350 |

The middle layer read at 88 to 148 pixels, between the far identity and the v1 fine layer. The near layer needed about 20% to 60% more pixels than the v1 fine layer, so a closer read. It also holds 120 bytes where v1 holds 160. Neighbour suppression on the atom grid mattered. In an earlier run without it, not kept in the CSV, the near layer needed 260 to 296 pixels flat.

Smallest reliable width in the phone views, soft reader. Every layout read the far layer at 100 pixels, the smallest still width tested.

| Layout | Still middle | Still near | Glare far | Glare middle | Glare near |
| --- | ---: | ---: | ---: | ---: | ---: |
| v1 | none | 222 | 222 | none | 700 |
| spread16 | 148 | 296 | 222 | 296 | not at 700 |
| spread17 | 148 | 296 | 222 | 296 | not at 700 |
| spread19 | 148 | 296 | 222 | 350 | 700 |
| spread20 | 148 | 296 | 222 | 350 | not at 700 |
| spread20m | 148 | 296 | 260 | 260 | 700 |
| window20 | 148 | 296 | 222 | 350 | not at 700 |
| window24 | 148 | 296 | 222 | 350 | not at 700 |

- Clipped white erases single black atoms on a white ground. No reader recovers them, so the near layer and the v1 fine layer both need a close, correctly exposed photograph.
- spread20m gives the middle layer 64 parity bytes by taking a second block from every far cell. Its middle layer survived glare from 260 pixels where spread20 needed 350. Its far layer became reliable at 44 pixels flat and 58 tilted with the soft reader, where spread20 needs 34 and 44, and at 10 m tilted it read 11 of 30 where spread20 read 30. That trades identity range for detail, against the priority order, so spread20 stays the preferred candidate.

## Damage

Exact reads out of 30 with a strap across the label, soft reader.

| Layout | Far at 65 px | Far at 222 px | Middle at 222 px | Near at 222 px |
| --- | ---: | ---: | ---: | ---: |
| v1 | 30 | 30 | none | 24 |
| spread16 | 20 | 25 | 23 | 21 |
| spread17 | 24 | 27 | 27 | 27 |
| spread19 | 28 | 30 | 13 | 26 |
| spread20 | 30 | 30 | 27 | 30 |
| spread20m | 22 | 30 | 30 | 30 |
| window20 | 25 | 27 | 26 | 17 |
| window24 | 25 | 30 | 30 | 18 |

- A far layer with 9 to 14 parity bytes lost the identity in some strap trials at every size. With 22 to 28 parity bytes it survived from 65 or 76 pixels, except in spread20m, whose far cells keep fewer atoms.
- The window layouts lost the near layer in 12 to 13 of 30 trials. Detail concentrated in one window is exposed to local damage. The spread layouts lost it in 0 to 9.
- spread19 has only nine middle parity bytes, and its middle layer failed most strap trials.

## Far layer alone

Smallest reliable width for a far layer with nothing else in the square. Each entry is soft / multi.

| Cells per side | Parity bytes | Flat | Tilted | Motion | Strap |
| ---: | ---: | --- | --- | --- | --- |
| 14 | 2 | 34 / 26 | 58 / 44 | 76 / 44 | never |
| 15 | 6 | 26 / 26 | 44 / 38 | 46 / 38 | never |
| 16 | 10 | 26 / 26 | 44 / 38 | 76 / 38 | never |
| 17 | 14 | 26 / 26 | 46 / 38 | 46 / 44 | – / 100 |
| 18 | 18 | 30 / 26 | 44 / 38 | 58 / 44 | 76 / 76 |
| 19 | 23 | 30 / 26 | 44 / 38 | 50 / 44 | 58 / 58 |
| 20 | 28 | 30 / 26 | 44 / 38 | 58 / 44 | 46 / 50 |
| 22 | 38 | 34 / 30 | 44 / 44 | 58 / 50 | 50 / 58 |
| 24 | 50 | 34 / 34 | 44 / 44 | 58 / 50 | 44 / 44 |

Range on a clean label is nearly flat from 15 to 20 cells. Fewer cells are larger but leave little parity. More cells add parity and survive a strap at a smaller size. Carrying the finer layers cost the far layer 0 to 8 pixels of width against the same cell count alone, with one exception: the 16-cell far layer alone was erratic with motion blur.

## Printing the signature

v1 starts its coarse frame with `CASEQR` in plain bytes, so a person or an AI model without a reader can recognise the format from the raw cells. The far frame above leaves it out. Three variants of spread20 were compared with 60 trials per condition. Results are in [v2_signature.csv](v2_signature.csv).

- **spread20sig** prints the six bytes at the start of the far layer, which leaves 22 parity bytes in place of 28. The reader expects the signature and fixes those bits before decoding.
- **spread20blind** prints the same label, read without that knowledge.
- **spread20midsig** puts six more bytes in the middle layer, which leaves it 8 parity bytes.

Exact far reads out of 60:

| Condition | No signature | Signature, reader expects it | Signature, reader blind |
| --- | ---: | ---: | ---: |
| Flat, 34 px, soft | 60 | 59 | 49 |
| Tilted, 43.78 px (10 m), soft | 58 | 58 | 33 |
| Motion, 50 px, soft | 24 | 5 | 1 |
| Motion, 58 px, soft | 57 | 56 | 38 |
| Motion, 43.78 px, multi | 12 | 6 | 0 |
| Strap, 65 px, soft | 59 | 55 | 50 |
| Strap, 222 px, soft | 60 | 60 | 59 |
| Strap, 222 px, hard | 51 | 46 | 42 |

- A reader that expects the signature loses little: nothing measurable flat or tilted, a few reads under a strap and at the edge of range with motion blur.
- A reader that does not expect it loses about one width step of range. Every CaseQR reader can expect it, so this row matters only for third-party readers.
- In the middle layer the signature is costly. Under a strap at 222 pixels the middle layer read in 30 of 60 trials, down from 52.

The first 48 far cells then spell `CASEQR`, most significant bit first, in the largest cells on the label. v1 spells it in its small coarse cells.

## What was built from this

The [three-layer carrier](v2-carrier.md) is the spread20 layout with the signature in the far layer. It carries the [version 2 frames](../SPEC-v2.md). Three sizes differ from the tables here, so that real records fit: far 28 bytes with 22 parity, middle 35 with 15 and near 132 with 68. The middle and near layers are also whitened, as the limits below ask for. The study layouts in this file stay as they were.

## Reading the results

- **Spread beat window for the far layer and under damage.** The window layouts read the near layer no sooner than the spread layouts and were more exposed to a strap. Nothing in these results favours nesting separate codes.
- **spread20 was the most balanced candidate.** It read the far identity at 10 m flat and tilted with soft decoding, kept it under a strap from 65 pixels, and kept the near layer under a strap. It is weaker than spread16 and spread17 with motion blur.
- **spread16 and spread17 read furthest but are fragile.** Their far layer has too little parity to survive a strap.
- **Motion at 10 m is not solved in a single frame.** It needs combined video frames, a faster shutter or a longer lens.
- **The near layer pays.** Expect a closer read and 120 bytes in place of 160, or a larger atom count than tested here.

## Limits

- All images are synthetic, isolated crops on a white surround. Scene search, dark cases, glare, focus, compression and real print quality are untested. Published guidance for ordinary barcodes asks for more pixels per cell than these simulations needed.
- The blur, noise and glare models are simple, and the glare strength is fixed, where a real phone adapts its exposure. The reader settings were chosen on the same kind of scenes and were not tuned on a separate set.
- The multi-frame reader assumes eight independent views of one tracked label. Real video frames are correlated.
- In the four original views, detection failed in 2,521 reads at 22 to 30 pixels and in 156 reads above that, all tilted or with motion. Those count as misses.
- No wrong payload was accepted in 107,580 reads, nor in the 37,440 reads of the signature comparison. This is not a false-positive estimate for scenes without labels.
- The main tables use a far frame without the `CASEQR` signature. [Printing the signature](#printing-the-signature) measures the cost of keeping it. A v2 reader must keep reading v1.
- Random payloads keep each far cell balanced. Real records with padding would need a fixed scrambling mask on the finer layers.
- Layouts, parity splits and atom positions are a first pass. An 18-cell layout was not tested.

## Screen test with a real camera

The [desktop simulator](https://github.com/kinglevel/tour-caseQR/tree/v2/desktopsimulator) shows these layouts full screen at a known physical size and reads photographs of them. It is a test tool on the `v2` branch and stays off the main branch.

Two sessions were photographed with an iPhone 17 Pro Max on 2026-12-22: v1 beside the 20-cell spread layout, test ID A, black squares 116.5 mm wide. No wrong identity was accepted in any photograph or frame.

| Session | Screen | v1 identity | v2 identity | v2 middle layer |
| --- | --- | --- | --- | --- |
| 1, video 1080p, 177 frames | full brightness, overexposed | 124 frames, from 62 px | 125 frames, from 62 px | 69 frames, from 92 px |
| 2, video 1080p, 126 frames | 4 to 6% light output | 64 frames, from 51 px | 84 frames, from 37 px | 21 frames, from 96 px |
| 1, 9 stills 48 MP | full brightness | 9 of 9 | 9 of 9 | close-ups and 1 of 4 distant stills |
| 2, 9 stills 48 MP | 18 to 25% and 4 to 6% | 7 of 9 | 9 of 9 | 3 of 7 distant stills |

- With the screen dimmed, v2 identity read at 37 px against 51 px for v1. That agrees with the simulated 34 to 44 px and 50 to 58 px.
- At full brightness the screen blooms in the photograph and erases the black. Both labels then stop at the same size, because the square is no longer found.
- The near layers read only in close-ups, at 1,200 px and above. Two causes were found. A 48 MP still has about half the detail of its pixel count, so 340 px in a still compares with about 170 px in the tables above. The brighter sessions were also overexposed, which erased single black atoms. The still and glare views model both.
- After the reader was changed to judge marks against their surroundings, the middle layer verified in four of the distant stills, at 239 to 662 px, where it had verified in two.
- These are single takes with one test ID on an emitting screen. They do not replace a printed trial.

## Reproduction

```sh
.venv/bin/python -B optical/v2_study.py --budget
.venv/bin/python -B optical/v2_study.py --trials 30 --views flat tilted motion strap still glare > /tmp/v2_study.csv
```

The full run takes several minutes on 12 cores.

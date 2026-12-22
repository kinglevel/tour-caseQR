# A single-frame CaseQR experiment

[Warehouse benchmark](warehouse.md) · [Baseline CSV](warehouse.csv) · [Recognition guide](../docs/recognition.md)

**First print candidate: corner dots (pattern 3).** The goal is to preserve identity at low resolution. The quadrant variant recovers detail sooner. This is a feasibility study with simulated images. The [sample](sample.png) contains artificial test bytes and is unsuitable for asset tagging.

See the [paired layout experiment](layout-study.md) and [print trial protocol](../docs/print-trials.md) for whitening, corner cues and fine-dot survival. The [v2 layer study](v2-study.md) simulates a separate far layer for identity. The [three-layer carrier](v2-carrier.md) built from it prints version 2 frames. The version 1 carrier described here is unchanged.

## Prior work

[Chou and Wang](https://www.mdpi.com/1424-8220/24/10/3055) demonstrated two messages in the same footprint using equal QR versions. [Hierarchical ArUco research](https://ishikawa-vision.org/vision/aruco_array/index-e.html) explores coarse-to-fine localization. [AprilTag](https://github.com/AprilRobotics/apriltag) is a useful reference for finding square markers. This prototype uses a custom OpenCV detector. Ordinary QR and AprilTag readers cannot be assumed to recognize this format.

## Mapping

A 37 × 37 square has a one-cell black perimeter, two white cells inside it and a 31 × 31 data area. Allow four more white cells outside each edge in the sample. Read the first 960 positions in row-major order. The final square is solid black.

Each data square carries one coarse bit in average brightness and two detail bits in the location of an inverted corner. Black represents zero, white one. Detail bits select row then column. Pattern 2 inverts one quadrant. Pattern 3 inverts one cell in a 3 × 3 tile, increasing coarse contrast from 50% to about 78%. At 100 mm active width the latter dot is about 0.90 mm wide.

Each synthetic message includes its CaseQR header, a shared 16-byte test identifier, random filler and a big-endian CRC-32. Append 80 Reed–Solomon parity bytes separately to the 40-byte and 160-byte payloads. The resulting 120 and 240 bytes exactly fill the grid, most significant bit first. Test records do not validate the proposed field semantics.

The reader finds dark contours, fits a quadrilateral to each convex hull, refines its edges, rectifies the view and tries four rotations. It averages each square for identity and selects the most contrasting corner for detail. It checks header, Reed–Solomon decoding, checksum and matching IDs. It currently needs the pattern family as input and a valid coarse read for detail. Its early signature filter can discard a damaged but recoverable message. No online lookup is used.

## Synthetic results

[Raw CSV](results.csv) contains 30 seeded trials for each combination of two designs, five conditions and six nominal widths. Entries below are exact identity / exact pair counts out of 30 for pattern 3. Width is the projected active square before tilt, excluding margins.

| Width in pixels | Flat | Tilted | Motion | Scuff | Broken border |
|---:|---:|---:|---:|---:|---:|
| 74 | 15/0 | 0/0 | 0/0 | 0/0 | 16/0 |
| 111 | 30/0 | 30/0 | 0/0 | 30/0 | 30/0 |
| 148 | 30/0 | 30/0 | 30/0 | 30/0 | 30/0 |
| 222 | 30/30 | 30/28 | 30/0 | 30/30 | 30/30 |
| 296 | 30/30 | 30/30 | 30/30 | 30/30 | 30/30 |
| 444 | 30/30 | 30/30 | 30/30 | 30/30 | 30/30 |

At 111 pixels tilted, pattern 2 recovered zero identities versus 30 for pattern 3. At 148 pixels flat, pattern 2 recovered 30 full pairs versus zero for pattern 3. A border gap originally prevented all detection. Switching to convex hulls recovered all pattern 3 identities at 111 pixels for the tested gap.

All runs use a white background, one fully visible marker, random in-plane rotation and subpixel translation, threefold supersampling, 0.7-pixel Gaussian blur and five grayscale levels of noise standard deviation. Tilt compresses one axis to 65% before perspective distortion. Motion adds five pixels of horizontal box blur. The scuff and border tests erase separate rectangular patches. Conditions are tested individually. No incorrect payload was accepted across 1,800 positive trials. This is not a false-positive estimate for scenes without labels.

## Reproduction

Run from the repository root with Python 3.12. Dependencies are isolated from the core codecs. Once installed, the simulation works offline.

```sh
python3.12 -m venv /tmp/caseqr-lab
/tmp/caseqr-lab/bin/python -m pip install -r optical/requirements.txt
/tmp/caseqr-lab/bin/python optical/check.py
/tmp/caseqr-lab/bin/python optical/probe.py --trials 30 > /tmp/caseqr-results.csv
```

## Next test on real cases

Print both patterns at 60, 100 and 150 mm active widths with an additional white margin. Record printer resolution and stock. Use a camera with known focal length in pixels. For a frontal view, expected pixel width is approximately focal length in pixels × active width / distance in matching units. Measure the actual projected width in the frame. Start around 150 pixels for identity and 300 for detail and sweep above and below them.

Test handheld motion, glare on laminate, stage lighting, occlusion, multiple adjacent cases, blank cases and unrelated barcodes. Record correct reads, missed reads, cross-case associations, false detections and latency separately. The simulation establishes no guaranteed distance or minimum sticker size.

## iPhone distance targets

Recover all 40 identity bytes at 5 m initially and 10 m as a stretch target on a 200 mm square including its white margin. Prioritize 0.5× and 1×. The [iPhone 16 Pro specifications](https://support.apple.com/en-us/121031) give three physical lens equivalents of 13, 24 and 120 mm. The 2× crop is not a fourth lens.

[Runner](iphone.py) · [Baseline CSV](iphone-baseline.csv) · [With coarse retry](iphone.csv)

This is a pinhole projection and synthetic image test. Assume full-width landscape stills at 4032, 5712 or 8064 pixels, with a 4:3 aspect ratio, and 3840-pixel video cropping only vertically. Focal length in pixels is the 35 mm equivalent times 1.25 times horizontal pixels divided by the 35 mm frame diagonal (43.27 mm). Multiply by 0.2/10 and 37/45 for the active span. Actual lens correction, switching, stabilisation, exposure, sensor sampling, focus, noise reduction and compression need device tests. An isolated crop simplifies scene detection.

The optional retry takes the central third of each coarse cell and subtracts 0.21 times the sum of its four neighbours after centring intensities. It runs only if ordinary decoding fails. Calibration used different synthetic payloads from this benchmark. Both readers saw the same 3,690 test images. The rows below count exact identity reads out of 30 per condition with retry. Tilt and five-pixel horizontal blur are separate stress tests. No incorrect payload was accepted with retry.

### First milestone at 5 m

| Lens | Capture | Active px | Frontal | Tilt | Motion |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.5x | 4K | 47.43 | 2 | 0 | 0 |
| 0.5x | 12 MP | 49.8 | 22 | 0 | 0 |
| 0.5x | 48 MP | 99.61 | 30 | 30 | 18 |
| 1x | 4K | 87.57 | 30 | 30 | 0 |
| 1x | 12 MP | 91.95 | 30 | 30 | 2 |
| 1x | 24 MP | 130.26 | 30 | 30 | 30 |
| 1x | 48 MP | 183.89 | 30 | 30 | 30 |
| 5x | 4K | 437.84 | 30 | 30 | 30 |
| 5x | 12 MP | 459.74 | 30 | 30 | 30 |

At 5 m the 1× 4K simulation recovered all stationary and tilted identities but none with five-pixel blur. Prioritize a physical comparison of this mode against 1× 24 MP stills. Ultra Wide 4K remains unreliable even in frontal views.

### Stretch target at 10 m

| Lens | Capture | Active px | Frontal | Tilt | Motion |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.5x | 4K | 23.72 | 0 | 0 | 0 |
| 0.5x | 12 MP | 24.9 | 0 | 0 | 0 |
| 0.5x | 48 MP | 49.8 | 22 | 0 | 0 |
| 1x | 4K | 43.78 | 0 | 0 | 0 |
| 1x | 12 MP | 45.97 | 0 | 0 | 0 |
| 1x | 24 MP | 65.13 | 30 | 13 | 0 |
| 1x | 48 MP | 91.95 | 30 | 30 | 2 |
| 5x | 4K | 218.92 | 30 | 30 | 30 |
| 5x | 12 MP | 229.87 | 30 | 30 | 30 |

At 10 m, test the main lens at 48 MP first. Neither priority lens meets the 4K single-frame target in this model. A zero is a failure of this prototype at the simulated settings, not a proof of impossibility.

```sh
/tmp/caseqr-lab/bin/python optical/iphone.py --baseline > /tmp/iphone-baseline.csv
/tmp/caseqr-lab/bin/python optical/iphone.py > /tmp/iphone.csv
```

## Earlier 15 m reference experiment

Recover the complete 40-byte identity at 15 m from a 200 mm square. This test assumes 200 mm includes the four-cell white margin on all sides. Any human-readable text sits outside that square. It is a test point, not a mandatory label size. Physical validation is outstanding.

[Print target SVG](finder-200mm.svg) · [PNG preview](finder-200mm.png) · [Paired results](distance.csv) · [Simulation](distance.py)

The candidate has a long L at one corner and paired tabs at the other three, occupying the inner white band. The extra ink uses no payload cells. After finding a square the reader scores all four rotations against the template and tries the strongest first. The signature and checksum remain necessary. The L identifies the symbol's reading direction only. It has no relationship to case orientation.

For a centred rectilinear camera, active width in pixels equals horizontal pixel count × (200/15000) × (37/45) / (2 × tan(horizontal field of view / 2)). This models optical field of view before any resizing. Cropping and enlarging an existing frame cannot recover missing sensor detail.

| Camera width | Horizontal view | Active pixels | Flat | Tilted | Motion |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3840 | 60° | 36 | 0 | 0 | 0 |
| 3840 | 30° | 79 | 30 | 0 | 0 |
| 3840 | 25° | 95 | 30 | 14 | 0 |
| 3840 | 20° | 119 | 30 | 30 | 10 |
| 3840 | 16° | 150 | 30 | 30 | 30 |
| 3840 | 12° | 200 | 30 | 30 | 30 |
| 7680 | 60° | 73 | 8 | 0 | 0 |

Counts are exact identity recoveries per 30 synthetic trials with the tabbed frame. Flat, perspective compression and five-pixel motion blur were tested separately. The simulation renders an isolated crop at projected sensor resolution. It does not test searching a busy full camera frame. In paired trials the plain frame also passed all 90 tests at 16°. At 25° tilted, tabs recovered 14 versus 8 for plain. This is limited evidence for a finder improvement. Lens choice dominates the results.

### Physical test procedure

1. Print the SVG at actual size without page fitting. Measure the black perimeter across its outside edges. It should span 164.44 mm within the 200 mm white square. The data are synthetic.
2. Start at 5 m with 0.5× and 1×, then repeat at 10 m. Test 4K video frames separately from still photographs and verify the actual lens and output resolution. Save original frames. Record light, distance, tilt, movement, shutter speed and lens setting. Include multiple cases and negative controls. Check actual active pixel width.
3. Run the fixture checker on original photos. If full-frame detection fails, compare a native-resolution crop to separate detection failures from decoding failures. The detector currently checks only three large dark contours. Record misses and wrong identities separately. Repeat at close range for detail.

```sh
/tmp/caseqr-lab/bin/python optical/distance.py --trials 30 > /tmp/paired.csv
/tmp/caseqr-lab/bin/python optical/scan_test.py optical/finder-200mm.png
```

## Discovering the format from pixels

After rectification, try each quarter turn. Ignore the perimeter and two white cells inside it. Read the central colour of each data cell left to right, then top to bottom. Pack white as 1, black as 0, most significant bit first. Continue across the 31-cell row boundary without padding. The first 56 cells of a clean v1 identity marker yield `43 41 53 45 51 52 01` (`CASEQR` followed by the coarse tag).

Independently, read the contrasting corners of the first 28 cells as top left 00, top right 01, bottom left 10 and bottom right 11. The same packing yields `43 41 53 45 51 52 41`. This second copy of the signature also identifies the fine layer. Neither check needs a UUID database. These are discovery clues only. Damage can obscure them, so try error correction before rejecting a candidate and validate both frames before trusting asset data. See the [blind trial](../CONTRIBUTING.md#blind-recognition-test).

## Dark backgrounds

The current reference reader searches external contours. In a showroom screenshot test, a dark surround connected around the label and the reader missed the inner marker. Cropping to the printed label recovered both layers. The three examples in the [department image](../docs/images/departments.png) also decoded individually against a light surround at native resolution. This is a detector limitation observed on rendered images. Include uncropped photographs of labels on black cases in field trials and compare them with crops of the same frames.

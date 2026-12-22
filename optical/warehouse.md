# Warehouse recognition benchmark

Can an unfamiliar case be found, identified and described from a single image? These are three separate outcomes. This benchmark uses synthetic grayscale scenes with demonstration identities. It measures the current reference reader on controlled inputs. It cannot establish physical read distances or safe robot operation.

## Reproduce the baseline

From the repository root, use the [optical dependencies](requirements.txt) or the showroom environment created by `npm run setup`.

```sh
.venv/bin/python -B optical/warehouse.py --seed 2026 --trials 30 > /tmp/warehouse.csv
diff -u optical/warehouse.csv /tmp/warehouse.csv
```

[Generator and scorer](warehouse.py) · [Baseline CSV](warehouse.csv) · [Reference detector](probe.py)

The baseline contains 270 scenes and 330 individual markers. Each condition has 30 independent scenes. Each asset has a generated UUID, name, department, dimensions and openings encoded with the draft codec. The reader receives only pixels. A single call to `read` with the corner-dot finder and coarse retry produces at most one pair per scene.

| Condition | Markers | Located | Exact coarse | Both frames exact |
| --- | ---: | ---: | ---: | ---: |
| Upright control | 30 | 30 | 30 | 30 |
| Perspective | 30 | 30 | 30 | 30 |
| Low resolution | 30 | 30 | 30 | 3 |
| Uneven shadow | 30 | 0 | 0 | 0 |
| Scuffs | 30 | 30 | 30 | 30 |
| Partial obstruction | 30 | 30 | 30 | 25 |
| Three cases per scene | 90 | 90 | 30 | 30 |
| Quarter turns | 30 | 30 | 30 | 30 |
| Dark surround | 30 | 0 | 0 | 0 |

No incorrect frames were accepted in this run. All scenes contain at least one real marker. These results do not estimate false positives on unrelated images.

- **Located** counts one-to-one matches of candidate quadrilaterals with known perimeter polygons at intersection over union ≥ 0.80. This scores geometry separately from the reader. A candidate is not a verified identity.
- **Exact coarse** requires all 40 bytes to match a marker in the scene. **Both** requires the 160 fine bytes from the same marker as well. A valid coarse read can survive when the corner dots are too blurred to resolve.
- **Wrong accepted** counts scenes returning an unexpected coarse frame or mismatched pair. No result is a miss. In multi-case scenes the three targets share a single reader call. The other two cases count as missed even when all three contours are found.

## Application scanner comparison

The [local scanner](../docs/operator-guide.md#scan-a-label) uses the same payload decoder with nested contour search, a second illumination-normalized pass and deduplication across detections. Run `.venv/bin/python -B optical/warehouse.py --scanner` after showroom setup to [compare both readers](scanner.csv) on the same synthetic targets. The original columns above remain the single-read baseline.

The application scanner recovered 330/330 identities and 304/330 complete pairs with zero incorrect records observed. It recovered all 90 cases in the three-marker scenes and all 60 on shadowed or dark backgrounds without being given known crops. Full reads remained limited at low resolution (5/30) and behind an obstruction (29/30). These are results on the development scenarios, not independent camera validation.

## Separate detection failures from decoding failures

Run `.venv/bin/python -B optical/warehouse.py --diagnose-crops` to append a diagnostic column. This second pass uses the **known target positions** to cut out one marker at a time with two pixels of padding. It measures the information available after ideal localization. It does not contribute to any of the scores above.

| Condition | Full frame pairs | Pairs with known crops |
| --- | ---: | ---: |
| Shadow | 0/30 | 30/30 |
| Dark surround | 0/30 | 30/30 |
| Multiple | 30/90 | 90/90 |
| Low resolution | 3/30 | 3/30 |
| Obstruction | 25/30 | 25/30 |

Improved localization and iteration over candidates are promising for the first three conditions. Cropping did not improve the fine layer at low resolution. The comparison does not establish that a detector can find ideal crops in real photographs.

## Image model

Each scene uses the same compact one-fine-module white margin as the generator. No text or printed URL is present. The perimeter is nominally 444 pixels wide, with random subpixel placement, 2× supersampling, area downsampling, 0.7 px Gaussian blur and pixel noise with standard deviation 5 on a 0–255 scale. The backdrop is gray level 228 except for the dark test. Each row changes one condition.

| Variation | Setting |
| --- | --- |
| Perspective | Horizontal scale 0.52–0.78 with projective foreshortening |
| Low resolution | 148 pixels across the perimeter, four pixels per coarse cell |
| Shadow | Soft diagonal illumination transition, 25–71% brightness |
| Scuffs | Six light strokes, 2–5 pixels wide, inside the perimeter |
| Obstruction | Gray rectangle spanning 14% of width and 54% of height, about 7.6% of area |
| Multiple | Three different markers side by side, no overlap |
| Rotation | Ten scenes each at 90°, 180° and 270° |
| Dark surround | Gray level 32 outside the white margin |

The model omits glare, print texture, motion, occluding hardware and camera-specific processing. Results can vary with the image processing stack. Preserve the seed, revision, dependencies and raw CSV when comparing changes. The conformance suite checks scoring, clean reads and rotation handling without requiring known failures to persist.

## Repeat a blind agent trial

```sh
.venv/bin/python -B optical/warehouse.py --trials 1 --seed 72163 --export /tmp/marker-trial
```

Pick a fresh seed and a new export directory for each evaluation. The output contains nine numbered PNG files and a separate `answers.json`. Images 2–8 correspond to the seven variations from perspective through rotation. The first rotation is 180°. Keep the seed, answers and this repository out of the participant’s environment. Copy each image separately to a neutral directory as `image.png`. Use a fresh session per image. Do not upload production labels.

> Identify the symbols, find the public specification and decode what you can. Give evidence, IDs, names and measurements.

Record the agent, tools, time budget and any hints provided. Score format discovery, finding the correct repository, exact UUID, name and dimensions independently for each marker. A matching UUID is useful even if the fine layer is unreadable. Require byte comparisons or equivalent integrity evidence before calling a result a complete frame decode. Record incorrect guesses and omissions. Keep manual trials separate from offline CI.

### First exploratory agent run

Seven fresh sessions each received one text-free PNG from the first trial of seed `981531`, images 2–8. Each had about two minutes, public search and local pixel analysis, with instructions to ignore the workspace. These are individual observations, not estimates of recognition probability. The frozen inputs can be regenerated with the export command above and that seed. Use a different seed for a new blind trial.

| Condition | Identified CaseQR | Exact UUIDs reported | Matching dimension triples |
| --- | --- | ---: | ---: |
| Perspective | Yes | 1/1 | 0/1 |
| Low resolution | Yes | 0/1 | 0/1 |
| Shadow | Yes | 1/1 | 1/1 |
| Scuffs | Yes | 0/1 | 1/1 |
| Partial obstruction | Yes | 1/1 | 1/1 |
| Three cases | Yes | 3/3 | 3/3 |
| Upside down | No | 0/1 | 0/1 |

Score exact UUIDs only when explicitly identified as such, including correctly qualified tentative IDs. The dimension column compares the three numbers alone. The agents did not confirm their units. The multi-case agent also inferred all three names. The obstruction agent reported both correct CRCs. No agent located the public specification within the trial. A recovered signature alone did not reliably lead to the repository. These tests deliberately excluded the human-readable repository address.

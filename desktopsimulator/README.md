# Desktop simulator

A test tool for the [v2 layer study](../optical/v2-study.md) and the [three-layer carrier](../optical/v2-carrier.md). It shows labels full screen on a laptop at a known physical size, so a phone camera can be tried against them before anything is printed. A second script reads the photographs.

**Keep this folder off the main branch.** It is not part of the CaseQR format, the codec or the app. The labels carry demonstration records or synthetic test IDs.

## Ready to print

`print/trunk-v1-200mm.svg` and `print/trunk-v2-200mm.svg` are the same demonstration trunk at 200 mm in both versions, for the [first printed comparison](../docs/print-trials.md#compare-version-1-and-version-2). Print at actual size on A4.

## Setup

Use the repository's Python environment and add pygame once.

```sh
.venv/bin/python -m pip install -r desktopsimulator/requirements.txt
```

## Show the labels

```sh
.venv/bin/python -B desktopsimulator/show_labels.py
```

By default the version 1 carrier (`caseqr1`) is on the left and the version 2 carrier (`caseqr2`) on the right, exactly as the app prints them, with the published example records as test IDs A, B and C. The study layouts (`v1`, `spread20` and the others) with random payloads are still available through `--layouts` and the up and down keys. Every black square has the same width, so one photograph compares them under the same conditions.

- The display reports its own width in millimetres. The script uses that to draw to scale and prints what it found.
- Measure the grey bar under the labels with a ruler. It should be 100.0 mm. If it measures something else, rerun with `--measured` and that number.
- The text at the bottom gives the distances that match 5, 10 and 15 m for a 200 mm label.
- Left and right change the test ID. Up and down change the v2 layout. H hides the text. Esc quits.

`--layouts spread20` shows one label alone and larger. `--help` lists the other options.

### Screen brightness

A bright screen in a dim room overexposes in photographs and washes out the black. The script reads the display brightness from macOS and shows it in the text at the bottom of the screen, so it appears in every photograph unless the text is hidden. It also appends each run to `tests/sessions.csv` with the time, layouts, test ID, brightness and scale. A new row is added when the brightness keys are used, when a key changes the labels and on exit.

Two values are recorded: the slider position and the light output as a share of the display's maximum. Lower the brightness, or pass `--white 140` to draw white as grey, until the black border looks solid black on the phone. The reading uses a private macOS interface and shows as unknown if that is unavailable.

## Read the photographs

```sh
.venv/bin/python -B desktopsimulator/read_photos.py photo1.jpg photo2.jpg
```

Each row names the layout, the test ID, the width of the black square in the photo in pixels and the layers that verified.

## Limits

- pygame draws at the display's drawing size, not at the panel's native pixels. On a MacBook set to "More Space" that is about six drawn pixels per millimetre. Sizes are exact. Edges are slightly softer than the panel could show.
- A screen is brighter and sharper than a printed label, and it glows. This tests the camera and the reader, not print quality.
- The size readout comes from macOS. Other systems need `--screen-mm`.

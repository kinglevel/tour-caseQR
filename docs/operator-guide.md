# CaseQR operator guide

[Project overview](../README.md) · [Binary specification](../SPEC.md)

## Scan or create at caseqr.org

Open [caseqr.org](https://caseqr.org/) on desktop or mobile. Scanner opens by default. Choose **Use camera** to grant camera access, or **Choose image** for an existing file. Select [Generator](https://caseqr.org/#generator) to make a label. Narrow screens show **Scan**, **Create**, **Examples**, **Faces** and **Spec**.

The hosted version runs the codec in your browser. Case fields and photos stay on your device. Allow the initial download to finish before disconnecting. Reloading, sample images, orientation sheets and the specification may need connectivity.

## Run the tag showroom

Use Node.js 22+ and Python 3.12. From the repository root run:

```sh
npm ci
npm run app
```

Open [the local app](http://127.0.0.1:4173). The first run creates a Python virtual environment and downloads the required packages. After setup the app uses local assets, code and dictionaries. No external API or account is needed. Set `PORT` to change the loopback port. Stop with Ctrl+C.

- **Generator** edits one physical identity. Set dimensions, openings, wheel positions and relationships. Choose a [touring footprint](research.md#touring-footprints) in cm or type custom measurements. Width and depth edits preserve the edge offsets of four mirrored mounts. Check other layouts manually. Inspect the binary frames, download an SVG or print at actual size. Marker width includes the white margin. The two asset bands and version line add height.
- **Showroom** includes twelve example tags in the current format, with department filters and on-screen inspection. Use a template to create a fresh UUID without example links or compatibility membership. Example exports carry demonstration UUIDs. Use the generator for real objects.
- **Orientation** provides the six universal face codes using a standard QR byte-mode carrier. A binary-aware reader is required. The experimental identity carrier uses a custom dual-resolution layout.
- **Specification** reads the local v1 draft, followed by version 2. The app does not store drafts across reloads. Save the input and frames through the binary inspector before closing the page.

**Repository rule:** the showroom must agree with the specification. Generation is blocked until local conformance checks pass. See [testing and specification review](../CONTRIBUTING.md) and run `npm run test:all` with Chrome before merging changes.

## Scan a label

Open [Scanner](http://127.0.0.1:4173/#scanner) after running `npm run app`. Choose an image or drop it on the preview. The browser accepts PNG, JPEG, WebP and exported SVG labels. An SVG is rendered as pixels before decoding. **Use camera** requests video only. Focus and choose **Capture and read**. The browser sends the still to the loopback server and stops the camera. Use **Clear** to discard results. Images are processed in memory.

- **Both layers** means the reader recovered a matching, validated pair. Expand the data to inspect physical details and raw hex, or download JSON. **Open in generator** replaces the current draft after confirmation, preserves the scanned UUID for the same object and selects the label format that was scanned. Check the actual measurements and select the print width before printing. Demonstration IDs open as fresh templates.
- **Identity only** means the fine record is unavailable. Try a sharper crop or move closer. No missing geometry is inferred.
- **Orientation** names a universal face. It does not identify a case.
- A **version 2** label reports **Identity only** (UUID, department and object type, without the name), **Identity and dimensions** (adds the name and external dimensions) or **All three layers**. Move closer for more. See [version 2 labels](#version-2-labels).
- The scanner lists distinct records, so repeated copies of one sticker do not count as separate assets. It cannot guarantee that every visible object has been found. Scan individual cases again if a result is missing.

### Command line and local API

After `npm ci`, run `npm run decode -- photo.jpg` or `npm run --silent decode -- photo.jpg --json`. The command sets up the local Python dependencies on first use. Supply `-` for standard input. JSON output contains a `results` array with status `complete`, `coarse` or `orientation`. Version 2 labels add `"version": 2` and use status `identity`, `summary` or `complete`, with the frames under `identity`, `middle` and `near`. An unreadable image returns an error and a nonzero exit code.

The loopback server also accepts raw PNG, JPEG or WebP bytes with the matching image content type. The raster limit is 16 MiB, 25 megapixels and 16,384 pixels per side. Larger accepted images are resized to at most 2,800 pixels on the long side for processing. The command line and the local server then also read squares that are small in the picture from the original pixels, so a distant label in a large photograph is not lost. The hosted site does the same when the device has the memory for it. The server does not accept a path or remote URL.

```sh
curl -H 'Content-Type: image/png' --data-binary @examples/trunk.png http://127.0.0.1:4173/decode
```

Treat decoded records as untrusted claims. See [security guidance](../SECURITY.md) and the [print trial protocol](print-trials.md).

### Version 2 labels

The generator starts in **V2**, the current format, under **Label format**. It prints the record on the [three-layer carrier](../optical/v2-carrier.md). The label prints `CASEQR V2`. Every record that fits a version 1 label fits a version 2 label, and the UUID stays the same when you reprint in the other format.

- A version 2 label is meant to give the identity from further away: UUID, home department and object type. The equipment name and external dimensions need a closer read, and wheels, openings and links a closer one still.
- The scanner, the command line and the hosted site read both versions. Older readers that know only version 1 cannot read a version 2 label.
- Choose **V1** under **Label format** for the earlier format. Printed field results for version 2 are not in yet, so check a trial print with your own camera before a large print run.

### Interactive 3D preview

The generator and expanded identity previews show the 3D model alongside the label. Choose a marker width preset (50, 75, 100, 150, 200 or 300 mm), drag the slider or enter a whole number from 1 to 5000 mm. Drag to orbit, use the wheel or zoom buttons, toggle the yellow envelope, and reset with the circular arrow. With the canvas focused, use arrow keys, +, − and Home. The preview needs WebGL 2 and runs offline.

The preview uses the decoded fine layer and shows display dimensions in millimetres. It preserves the encoded values and units in the binary payload. Custom geometry shows only the known envelope. A label appears at the selected print size when a suitable front surface is available. Cuboids use object type and construction to illustrate racks, drawers, trunks, platforms and other equipment. Face details, handles, stacking cups, label placement and wheel brackets are illustrative. Switching type preserves the declared shape, openings, measurements and wheels. Non-cuboid shapes retain their measured geometry without cuboid fittings. The envelope overlay shows the encoded transport bounds. Use the SVG or print control for actual labels.

## Try it offline

Use Python 3.10 or later. The binary codec uses only the standard library and local files. Run from the repository root.

```python
from uuid import uuid4
from caseqr import Body, encode_pair, decode_pair

coarse, fine = encode_pair(
    uuid=str(uuid4()), name="MAC AURA", department="lighting",
    object_type="trunk", construction="trunk", body=Body("cuboid"),
    axes=["600 mm", "400 mm", "500 mm"], openings=[(5, 2)],
)
assert decode_pair(coarse, fine)["name"] == "MAC AURA"
```

Generate a UUID once per object. Keep it when reprinting. Run `python3 -B -m unittest` to check the codec against the published fixtures. An independent Node.js check of framing, names, UUIDs, CRCs and the printed hex examples is available with `node tests/check_vectors.mjs`. Run `python3 -m tools.vectors` only when intentionally regenerating vectors. The optional [optical lab](../optical/README.md) has separate dependencies.

## Optical prototype

The first coarse-layer milestone is a complete identity read at **5 metres from a 200 mm marker**. **10 metres** is the stretch target. See the [camera requirements and simulation](../optical/README.md#iphone-distance-targets) and [200 mm test target](../optical/finder-200mm.svg). Both targets await physical validation.

[Read the two-distance experiment](../optical/README.md) or inspect the [synthetic test marker](../optical/sample.png). The optical layout is experimental.

## Offline operation

Label generation, scanning and interpretation MUST work without a network, registration, a shared database or prior knowledge of the individual case. A close scan must recover the UUID, physical definition and any supplied sorting fields. Report missing values as unknown. An offline reader can identify referenced UUIDs but cannot locate unseen objects.

## Agreed design

- Each physical case has a UUID. Tagging a removable wheelboard is optional. A tagged wheelboard has its own UUID.
- Every copy of an object's identity label carries the same UUID and physical description. A scanner can recover the dimensions without a lookup. Weight, contents and trip assignments stay outside the code.
- Record external width, depth and height in exact metric or imperial units, including permanently attached wheels. The draft describes removable supports separately.
- Describe geometry, construction and openings independently. A rack or trunk can have multiple openings. Record the face and mechanism of each opening.
- Describe wheels individually, including mounting position, diameter, width, fixed or swivel type and whether a brake is fitted. A fitted brake does not imply it is engaged.
- Every case has a designated front. A universal FRONT marker is required. REAR, LEFT, RIGHT, TOP and BOTTOM are optional universal markers. None contains a case UUID.
- Rental companies choose sticker size, material and print quality. Identity labels can go on any face in any rotation.

See [department and name rules](../SPEC.md#rental-sorting), [physical measurements](../SPEC.md#measurement-convention), [orientation codes](../SPEC.md#universal-orientation-markers), [industry research](research.md) and [MVR/GDTF mapping](mvr-gdtf.md).

## Human-readable identity label

Every identity label, including accessory labels and reprints, MUST display exactly two legible asset fields outside the optical marker and its clear margin. Universal orientation markers are exempt.

1. **Equipment name** exactly as encoded, including spaces and punctuation.
2. **Home department** in words using EventColoring conventions. Apply the selected department colour where defined. For code 15 print the actual custom department name. For code 0 print `UNSPECIFIED`.

The generator prints **CASEQR V1** followed by `github.com/kinglevel/tour-caseQR` on a second line, centered below the square’s clear margin and above the department band. This fixed format identifier adds no payload bytes. The compact identity label leaves one fine module of white around the perimeter (about 0.88 mm at 100 mm width). At 113 mm width the complete label is 161 mm tall. Check print alignment and scanning on the intended case surface. Orientation QR margins are unchanged.

To read a marker offline, see the [optical mapping](../optical/README.md#mapping), then the [binary specification](../SPEC.md). The [blind recognition test](../CONTRIBUTING.md#blind-recognition-test) uses only the square and its clear margin.

The UUID stays inside the optical marker. Do not print a full or shortened UUID. Generate both text fields from the encoded data and verify them before printing.

Example using the standard yellow Lighting accent:

```text
MAC AURA
LIGHTING
```

## Wheelboard pairing

A case can declare a matching wheelboard without giving its UUID. A tagged wheelboard can list multiple case UUIDs. Either side can reference the other independently. Adding a tagged board does not require reprinting the case label.

Check each pairing separately. Warnings are advisory and never block printing or scanning.

| Evidence | Guidance |
| --- | --- |
| Case declares a board without a UUID | Recommend tagging the board and updating both labels to reference each other. |
| Both records available, only one references the other | Recommend adding the missing reference. |
| Both records reference each other | No pairing warning. |
| Only one record available, with a UUID reference | Report the reverse reference as unverified. |

A scanner reading only the case cannot discover references stored exclusively on a board. A reference does not establish current attachment.

## Compatibility groups

Cases and interchangeable wheelboards can share a compatibility group UUID in their identity QRs. Anyone can generate the group UUID offline. It is separate from each object's individual UUID.

For example, 50 cases and 20 interchangeable boards can carry the same group UUID without listing every compatible object. A scanner can match a case and a board by comparing their group UUIDs offline. A group match identifies a compatible board, without assigning a particular board to a case or indicating current attachment.

Each object may belong to **at most one compatibility group**. Direct references to individual UUIDs do not count as group memberships.

## Scan and reprint

1. Scan the case symbol at close range and save its UUID, equipment name, home department (including any custom key) and optional group UUID locally for later use.
2. Scan the existing lid or wheelboard symbol at close range. For a first label, generate a new accessory UUID and enter its physical description.
3. Suggest an editable name for a new accessory using the [accessory naming rules](#accessory-naming). Preserve existing names on reprints.
4. For a new accessory, preselect the case’s home department, including any custom key. Show the selection and allow the operator to change it before printing. If the case is `UNSPECIFIED`, require an explicit selection. When pairing or reprinting an existing accessory, keep its recorded department unless the operator changes it.
5. If the case has a compatibility group and the accessory has none, preselect the case group. Show the operator which group will be inherited and offer an opt-out before printing.
6. Add a reference to the case UUID. Preserve the accessory UUID, physical description and existing references. If the accessory already belongs to a different group, flag the mismatch and leave its membership unchanged.
7. Check the printed name and department against the encoded values. Print the updated accessory label and replace any outdated copies on that accessory. The case label can stay in place. If the saved case record lacks a return reference, recommend updating it too.

## Accessory naming

Append a space and a suffix to the parent name. Show the suggestion before printing and allow the operator to edit it.

| Parent | Accessory | Suggested name |
| --- | --- | --- |
| `MAC AURA` | Wheelboard | `MAC AURA WB` |
| `AMP RACK` | Front lid | `AMP RACK FRONT` |
| `AMP RACK` | Rear lid | `AMP RACK REAR` |
| `LED PANEL` | Dolly | `LED PANEL DOLLY` |

Use [EventNaming](https://github.com/kinglevel/tour-EventNaming) draft 0.3.0 for editable suggestions. Try the compact suffix before shortening whole words. Drop a leading manufacturer only if explicitly supplied by the operator. Require manual input if the result still exceeds 16 characters. Never truncate or change the original case name.

Equipment names can express metric or imperial quantities. In measurement tokens, `10M` means ten metres, `10MI` ten miles, `10FT` ten feet and `10IN` ten inches. These are display tokens only. Geometry carries one shared unit flag. Never derive geometry from the equipment name.

The local [dictionary](../caseqr/eventnaming/naming.json) and validator work offline. Run these examples from the CaseQR directory.

```sh
python3 caseqr/eventnaming/eventnaming.py "MAC AURA XIP" --accessory front
python3 caseqr/eventnaming/eventnaming.py "Power Distribution" --measure 125 ampere
python3 -m tools.capacity
```

Maintainers with all three sibling clones can run `python3 -m tools.check_references` to compare the bundled naming files and department palettes with EventNaming and EventColoring. Review any differences before updating snapshots.

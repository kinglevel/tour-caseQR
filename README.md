# CaseQR

**One physical case, one long-lived identity.** CaseQR gives a roadcase or flight case a globally unique identifier (UUID) that crews, cameras and software can read offline across tours, companies and countries.

[Scan at caseqr.org](https://caseqr.org/) · [Generate a label](https://caseqr.org/#generator) · [Run locally](#try-a-case) · [Operator guide](docs/operator-guide.md) · [V1 draft](SPEC.md) · [V2 experiment](SPEC-v2.md) · [Build a reader](#build-a-reader) · [Contribute](#help-test-caseqr)

## Roadcase identification standard for touring crews

Flightcase identification starts with the shell. Assign its UUID once and keep the same label across tours as long as it remains readable and accurate. Changing the contents leaves the case identity intact. Anyone can issue an ID offline, without registration or a central database.

**Tour and logistics software handles per-tour labelling.** Use the CaseQR UUID to link the case to each job in your own system. That system can print temporary labels with the tour name, truck number, destination or unload order. Change those assignments as often as needed without replacing the CaseQR label.

For example, the same lighting trunk might travel on **Truck 2 to Stockholm** this week and **Truck 5 to Berlin** next month. Each tour can use its own software and label design. Both systems can reference the same UUID.

If the sticker wears out or the case’s recorded dimensions change, print an updated label **with the original UUID**. Give a different physical case its own UUID, even if it looks identical.

![Three demonstration labels from the showroom, MAC AURA for lighting, AMP RACK for audio and LED PANELS for video](docs/images/departments.png)

*These examples have shared demonstration IDs. Generate a fresh identity for each real object.*

> **V1 is a working draft.** You can generate labels, inspect their data and test the reference reader on rendered images today. The identity symbol uses an experimental optical format. Ordinary phone QR scanners cannot be relied on to read it. Field performance remains unverified.

## One label through the touring cycle

### Sort a mixed return

Two black trunks arrive marked **MAC AURA**. The printed name and home department tell the crew both belong in lighting. Only one goes back out tonight. A compatible camera could read each UUID from the coarse layer, and the rental system could match it against tonight’s load list.

### Check the next truck load

The example below is a **600 × 400 × 500 mm** lighting trunk. Its height includes the permanently fitted wheels. A close read also describes four swivel wheels, two with brakes, and a hinged top. A loader can compare its footprint with the remaining floor space. A planning tool can use those same measurements without retyping them.

![CaseQR showroom rendering of the MAC AURA trunk with four wheels and the matching printable label](docs/images/trunk.png)

*The showroom builds the preview from decoded data. Handles, trim and sticker placement are illustrations. A removable wheelboard is measured separately.*

### Find the missing wheelboard on site

At load-out, the **PROP RACK** is ready but its board is missing. In the [paired example](vectors.json), the rack carries the ID of **PROP RACK WB**. A crew member could scan candidate boards in the loading bay and confirm the exact match, even offline. The same approach works for tagged lids.

A tag cannot report where an unseen board is. A camera system that records sightings could add a last-seen location. [Pairing is optional](docs/operator-guide.md#wheelboard-pairing), so a rental company can start with cases alone.

## Why this matters for machine vision

A person recognizes a familiar trunk by its tape and wear. A camera in another warehouse may never have seen it. A common label gives both warehouses the same starting point, even when they use different inventory software.

| What a system can read | What a warehouse could do with it |
| --- | --- |
| Coarse layer · 40 bytes | Identify a case and suggest a return lane using its home department |
| Fine layer · 160 bytes | Compare external dimensions with a load plan and check accessory IDs |
| Separate FRONT marker · 12 bytes | Establish which face the case owner designated as front |

The distinction between **what stays with the case** and **what changes on each job** matters for robotics. The label describes the physical object. Current contents, weight, destination, brake engagement and obstacles need other information. A robot would still need to observe the scene before moving anything.

For a 200 mm marker, **5 m** is the first coarse-read target and **10 m** is the stretch goal. These are engineering goals. See the [camera simulations and their limits](optical/README.md#iphone-distance-targets) and the [warehouse recognition benchmark](optical/warehouse.md).

### Version 2 experiment

A [version 2 draft](SPEC-v2.md) puts the same record on a [three-layer carrier](optical/v2-carrier.md). The largest cells hold only the UUID, home department and object type, so the identity reads from further away. In [simulation and screen photographs](optical/v2-study.md) it read at about two thirds of the pixels version 1 needs. The generator can print either version and the scanner reads both. Version 2 is experimental and has not been printed and tested on cases.

## Try a case

Open [caseqr.org](https://caseqr.org/) on a phone or desktop and choose **Try an example**. Scanner opens first. Choose [Generator](https://caseqr.org/#generator) to create a label. On small screens the first two tabs are **Scan** and **Create**.

The site downloads the reader and generator to your browser. Images, camera frames and case data stay on your device. Once loaded, you can scan and generate in the open tab without a connection. For offline starts, install the local app.

Install Node.js 22+ and Python 3.12. Run these commands from the repository root.

```sh
npm ci
npm run app
```

Open the [local generator](http://127.0.0.1:4173/#generator). The first run downloads dependencies. After setup the app works offline.

1. Open **Showroom**, find **MAC AURA** and choose **Use** to create a fresh ID.
2. Select **80 × 60 cm**, then **120 × 60 cm**. Rotate the 3D view and watch the corner mounts follow the edges. Check the actual case measurements before printing.
3. Pick a marker width and inspect the bytes. Export the SVG for a trial print. Add a separate **FRONT** marker from **Orientation** to the designated face.

See the [operator guide](docs/operator-guide.md) for reprints, exact metric and imperial measurements, [EventNaming](https://github.com/kinglevel/tour-EventNaming) abbreviations and [EventColoring](https://github.com/kinglevel/tour-EventColoring) department colours.

## Decode a photo

Open the [local scanner](http://127.0.0.1:4173/#scanner) after starting the app. Drop an image, take a camera snapshot or select **Try an example**. The app reads identity markers and universal face stickers on your own computer. You can also use the command line without starting a server.

```sh
npm run decode -- examples/trunk.png
npm run --silent decode -- photo.jpg --json
```

![Local scanner showing both decoded layers of the MAC AURA sample](docs/images/scanner.png)

See [scanning and reprinting](docs/operator-guide.md#scan-a-label), the [physical print trial](docs/print-trials.md) and [whitening and orientation results](optical/layout-study.md).

## Build a reader

Found a **CASEQR optical marker** labelled **CASEQR V1** or **CaseQRV1**? Both spellings refer to the same draft. The printed repository address takes you to [kinglevel/tour-caseQR](https://github.com/kinglevel/tour-caseQR).

[Identify a marker from a photo](docs/recognition.md) · [Compare example images and decoded data](examples/) · [AI and reader summary](llms.txt)

### Dual-layer optical barcode

The coarse layer carries the case identity. At closer range, the fine layer adds physical details. Both share one square.

Start with the [optical mapping](optical/README.md#discovering-the-format-from-pixels) to extract the two data streams. Both begin with ASCII `CASEQR`. Use the [binary specification](SPEC.md) to interpret them. To try the decoding step without a camera, run this Python example from the repository root.

```python
import json
from pathlib import Path
from caseqr import decode_pair

tag = json.loads(Path("vectors.json").read_text())["labels"]["trunk"]
case = decode_pair(bytes.fromhex(tag["coarse"]), bytes.fromhex(tag["fine"]))
print(case["name"], case["department"], *case["axes"])
# MAC AURA lighting 600 mm 400 mm 500 mm
```

| Location | What you’ll find |
| --- | --- |
| [SPEC.md](SPEC.md) and [vectors.json](vectors.json) | V1 byte layout and reproducible examples |
| [SPEC-v2.md](SPEC-v2.md) and [optical/v2-carrier.md](optical/v2-carrier.md) | Experimental V2 frames and their three-layer carrier |
| [caseqr/](caseqr/) | Python codec, measurement rules and offline dictionaries |
| [deploy/](deploy/) | Browser build, tests and secure hosting for caseqr.org |
| [app/](app/) | Local generator, showroom, 3D preview and browser checks |
| [optical/](optical/) | Experimental reader, print targets and simulations |
| [tests/](tests/) and [tools/](tools/) | Codec tests, independent JavaScript checks and fixture generators |
| [docs/](docs/) | [Field research](docs/research.md), [capacity study](docs/capacity.md) and [MVR/GDTF mapping](docs/mvr-gdtf.md) |

## Toward a vendor-neutral industry standard

Our goal is for a case labelled by one supplier to work with another supplier’s software and a third company’s robot. We invite rental software developers, case manufacturers and robotics teams to implement the [v1 draft](SPEC.md) independently and compare results against the [same test vectors](vectors.json). A crew should be able to switch inventory systems without relabelling its fleet.

## Reading a label safely

Anyone can copy a label. A successful read identifies the claimed case and its declared measurements. Check the physical object before acting. The UUID is readable even when the printed name is covered. Use demonstration labels when sharing photos. See the [security model](SECURITY.md) and [dark-background detection limitation](optical/README.md#dark-backgrounds).

## Help test CaseQR

**Rental crews** can try a temporary label on a real case and report which details make returns or load-out easier. **Camera teams** can share both successful and failed reads. **Developers** can compare an independent decoder with the [published vectors](vectors.json).

[Report a field test](https://github.com/kinglevel/tour-caseQR/issues/new?template=field-test.md) with the printed width, distance, camera, lens, angle, lighting and what was recovered. Use demonstration labels when sharing photos. A detected square, a recovered ID and a verified full record are three different results.

Before proposing changes, read [CONTRIBUTING.md](CONTRIBUTING.md). The showroom must agree with the specification. Run `npm run test:all` with Chrome installed.

## Community and licence

[Governance](GOVERNANCE.md) · [Roadmap](ROADMAP.md) · [Change log](CHANGELOG.md) · [Launch checklist](docs/launch.md)

[Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md)

The original code, specifications, examples, data and documentation in this project are licensed under the [Apache License 2.0](LICENSE). Commercial and proprietary implementations are welcome. You can implement the format without registration or fees. Follow the licence terms when redistributing project material. Third-party works and trademarks remain subject to their own terms.

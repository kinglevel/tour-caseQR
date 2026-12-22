# CaseQR

**Open, offline identification for roadcases and flight cases.** Built for rental crews today and for the cameras and robots that could help them sort returns, plan truck loads and reunite equipment on site.

[Try the generator](#try-a-case) · [Operator guide](docs/operator-guide.md) · [V1 draft](SPEC.md) · [Build a reader](#build-a-reader) · [Contribute](#help-test-caseqr)

A truck comes back with black cases from three suppliers. Two trunks say **MAC AURA**. Both go to lighting, but only one belongs in the next load. How can a crew or a camera tell them apart when the supplier’s inventory system is unavailable?

CaseQR gives each physical case a permanent ID that anyone can issue offline. The label prints the short name and home department for the crew. A compatible reader can distinguish the two cases by ID and read their dimensions directly from the label. A local load list can then tell the crew which one goes back out.

![Three demonstration labels from the showroom, MAC AURA for lighting, AMP RACK for audio and LED PANELS for video](docs/images/departments.png)

*These examples have shared demonstration IDs. Generate a fresh identity for each real object.*

> **V1 is a working draft.** You can generate labels, inspect their data and test the reference reader on rendered images today. The identity symbol uses an experimental optical format. Ordinary phone QR scanners cannot be relied on to read it. Field performance remains unverified.

## One label through the touring cycle

### Sort a mixed return

The name and department stay readable without a device. A camera that resolves the coarse layer could also recover the unique ID, object type, short name and department code. Two identical names are fine. Each shell keeps its own ID across jobs and reprints. No supplier registration or shared database is required.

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

For a 200 mm marker, **5 m** is the first coarse-read target and **10 m** is the stretch goal. These are engineering goals. See the [camera simulations and their limits](optical/README.md#iphone-distance-targets).

## Try a case

Install Node.js 22+ and Python 3.12. Run these commands from the repository root.

```sh
npm ci
npm run app
```

Open the [local generator](http://127.0.0.1:4173). The first run downloads dependencies. After setup the app works offline.

1. Open **Showroom**, find **MAC AURA** and choose **Use** to create a fresh ID.
2. Select **80 × 60 cm**, then **120 × 60 cm**. Rotate the 3D view and watch the corner mounts follow the edges. Check the actual case measurements before printing.
3. Pick a marker width and inspect the bytes. Export the SVG for a trial print. Add a separate **FRONT** marker from **Orientation** to the designated face.

See the [operator guide](docs/operator-guide.md) for reprints, exact metric and imperial measurements, [EventNaming](https://github.com/kinglevel/tour-EventNaming) abbreviations and [EventColoring](https://github.com/kinglevel/tour-EventColoring) department colours.

## Build a reader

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
| [caseqr/](caseqr/) | Python codec, measurement rules and offline dictionaries |
| [app/](app/) | Local generator, showroom, 3D preview and browser checks |
| [optical/](optical/) | Experimental reader, print targets and simulations |
| [tests/](tests/) and [tools/](tools/) | Codec tests, independent JavaScript checks and fixture generators |
| [docs/](docs/) | [Field research](docs/research.md), [capacity study](docs/capacity.md) and [MVR/GDTF mapping](docs/mvr-gdtf.md) |

## Toward a vendor-neutral industry standard

Our goal is for a case labelled by one supplier to work with another supplier’s software and a third company’s robot. We invite rental software developers, case manufacturers and robotics teams to implement the [v1 draft](SPEC.md) independently and compare results against the [same test vectors](vectors.json). A crew should be able to switch inventory systems without relabelling its fleet.

## Help test CaseQR

**Rental crews** can try a temporary label on a real case and report which details make returns or load-out easier. **Camera teams** can share both successful and failed reads. **Developers** can compare an independent decoder with the [published vectors](vectors.json).

[Report a field test](https://github.com/kinglevel/tour-caseQR/issues/new?template=field-test.md) with the printed width, distance, camera, lens, angle, lighting and what was recovered. Use demonstration labels when sharing photos. A detected square, a recovered ID and a verified full record are three different results.

Before proposing changes, read [CONTRIBUTING.md](CONTRIBUTING.md). The showroom must agree with the specification. Run `npm run test:all` with Chrome installed.

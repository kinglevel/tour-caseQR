# CaseQR reference markers

Each PNG contains a square alone, so a reader has to recover the identity from pixels. Download the original PNG for testing. These are demonstration UUIDs. Generate fresh identities for equipment.

| [MAC AURA](trunk.png) | [PROP RACK](custom.png) | [PROP RACK WB](board.png) |
| --- | --- | --- |
| ![Trunk marker](trunk.png) | ![Rack marker](custom.png) | ![Wheelboard marker](board.png) |
| [Decoded trunk](trunk.json) | [Decoded rack](custom.json) | [Decoded board](board.json) |
| Metric, four swivel wheels | Imperial, custom department | Imperial, two fixed wheels |

The rack and wheelboard have distinct UUIDs, reciprocal references and one shared compatibility group. Their links describe a relationship. A reader still needs to see each object to confirm its presence.

## Compare a reader

Match each filename stem to the key under `labels` in [vectors.json](../vectors.json). Compare the recovered frames with the `coarse` and `fine` hex strings before comparing decoded fields. JSON preserves exact lengths as strings, so `39/2 in` and the input `19 1/2 in` represent the same width. The JSON files show reference decoder output. The [binary specification](../SPEC.md) defines interoperability.

## Version 2 example

[trunk-v2.png](trunk-v2.png) is the MAC AURA trunk on the experimental [three-layer carrier](../optical/v2-carrier.md). It decodes to the same [record](trunk.json). Its three frames are under `v2` in [vectors.json](../vectors.json), and the [version 2 draft](../SPEC-v2.md) defines them.

Follow the [recognition guide](../docs/recognition.md) to decode a PNG. After setup, run `.venv/bin/python -m tools.recognition` from the repository root to verify the images, JSON and [magnified cells](cells.svg). The check compares every layer in all four rotations, for both versions. Maintainers can regenerate the assets with `--write` after reviewing changes to the carrier or fixtures.

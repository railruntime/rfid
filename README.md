# RailRuntime — RFID checkpoints

Report equipment sightings at known checkpoints. The registry maps replaceable tag IDs to stable equipment IDs. A sighting cannot establish continuous occupancy or train clearance.

## Status

The Python 3 simulator generates one [draft passage file](https://github.com/railruntime/protocol/blob/main/RFID.md) per run using only the standard library. Physical reader hardware, transport and firmware are still open.

## Try a passage

For a [server rehearsal](https://github.com/railruntime/server/blob/main/docs/rfid.md), first register reader `reader-1` at checkpoint `west-yard` and assign synthetic tag `00A1` to an item in the roster. Use aligned clocks. Then run

```sh
python3 -B simulate.py --reader reader-1 --checkpoint west-yard --repeat 2 --miss 2 00A1 B202 FFFF > passage.json
python3 -B -m unittest -v
```

Import the file on **Railroad → RFID**. The simulator skips the second input and reports each remaining tag twice. Leave `FFFF` unassigned to exercise unknown reads. Retry with the same file to preserve its passage ID.

Use one-based `--miss` positions multiple times to omit several tags. Omit all tags for an empty window. The generator accepts hexadecimal byte pairs, preserves leading zeros and emits uppercase IDs. The limit is 128 reads after repetition. These are synthetic windows. They cannot predict radio performance.

[Component roadmap](ROADMAP.md) · [System proposal](https://github.com/railruntime/architecture/blob/main/SYSTEM_CONTEXT.md) · [Contributing](https://github.com/railruntime/.github/blob/main/CONTRIBUTING.md)

## License

[![License: GPL-3.0-only](https://img.shields.io/badge/license-GPL--3.0--only-blue.svg)](LICENSE)

RailRuntime firmware and supporting code are licensed under [GNU GPL version 3 only](LICENSE) (`GPL-3.0-only`). No linking exception is granted. Review the exact SDK, radio libraries and corresponding source before distributing a binary. See the [firmware checklist](https://github.com/railruntime/architecture/blob/main/LICENSE_REVIEW.md#firmware-distribution).

General documentation, including this README, is [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt). Third-party materials retain their own terms. See the [brand policy](https://github.com/railruntime/branding/blob/main/BRAND_USAGE.md) for names and marks.

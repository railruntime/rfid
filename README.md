# RailRuntime — RFID checkpoints

Report equipment sightings at known checkpoints. The registry maps replaceable tag IDs to stable equipment IDs. A sighting cannot establish continuous occupancy or train clearance.

## Status

The Python 3 simulator can generate an offline file or send [simulated passages](https://github.com/railruntime/protocol/blob/main/RFID.md) to a local server using only the standard library. Physical reader hardware, transport and firmware are still open.

## Try a passage

For a [server rehearsal](https://github.com/railruntime/server/blob/main/docs/rfid.md), first register reader `reader-1` at checkpoint `west-yard` and assign synthetic tag `00A1` to an item in the roster. Use aligned clocks. Then run

```sh
python3 -B simulate.py --reader reader-1 --checkpoint west-yard --repeat 2 --miss 2 00A1 B202 FFFF > passage.json
python3 -B -m unittest -v
```

Import the file on **Railroad → RFID**. The simulator skips the second input and reports each remaining tag twice. Leave `FFFF` unassigned to exercise unknown reads. Retry with the same file to preserve its passage ID.

Use one-based `--miss` positions multiple times to omit several tags. Omit all tags for an empty window. The generator accepts hexadecimal byte pairs, preserves leading zeros and emits uppercase IDs. The limit is 128 reads after repetition. These are synthetic windows. They cannot predict radio performance.

## Run a live virtual reader

Start the server locally, create a named operator account and register the checkpoint and tags as above. Open **Railroad → RFID** and run this example from the RFID repository. Replace `casey` with the operator’s username.

```sh
python3 -B live.py --username casey --reader reader-1 --checkpoint west-yard --interval 2 --count 6 --repeat 2 --miss 2 --delay 0.5 --offline-every 4 --offline-for 2 00A1 B202 FFFF
```

Enter the password at the prompt. Expect six windows of four reads each. At the fourth window delivery pauses for two intervals. Windows four and five arrive in order after reconnection. The interface shows elapsed time from observation to receipt, including the intentional delay. Keep clocks aligned.

- Omit `--count` to keep reporting until Ctrl+C. Each window repeats the same input pattern with a fresh ID. Run one process per simulated reader, using its registered pair.
- `--interval` sets seconds between generated windows (minimum 0.5). `--delay` sets the minimum delivery delay in seconds. Omit the offline flags for uninterrupted delivery. `--miss` and `--repeat` work like the file generator.
- The initial login requires an available server. During delivery, connection failures, HTTP 408 and server errors retry the original window with backoff up to 30 seconds. The queue holds 64 windows in memory, then generation pauses. A finite run waits for the queue to drain. Interrupting or exiting loses outstanding windows. Invalid submissions stop the run.
- This tool sends only to `127.0.0.1` over HTTP on port 8080 by default. Use `--port` for another local port. It uses a normal operator session and keeps credentials in process memory to renew that session. The reader ID is supplied by the operator. There is no physical device authentication.
- The server retains these simulated observations. Use a demo database for long rehearsals.


[Component roadmap](ROADMAP.md) · [System proposal](https://github.com/railruntime/architecture/blob/main/SYSTEM_CONTEXT.md) · [Contributing](https://github.com/railruntime/.github/blob/main/CONTRIBUTING.md)

## License

[![License: GPL-3.0-only](https://img.shields.io/badge/license-GPL--3.0--only-blue.svg)](LICENSE)

RailRuntime firmware and supporting code are licensed under [GNU GPL version 3 only](LICENSE) (`GPL-3.0-only`). No linking exception is granted. Review the exact SDK, radio libraries and corresponding source before distributing a binary. See the [firmware checklist](https://github.com/railruntime/architecture/blob/main/LICENSE_REVIEW.md#firmware-distribution).

General documentation, including this README, is [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt). Third-party materials retain their own terms. See the [brand policy](https://github.com/railruntime/branding/blob/main/BRAND_USAGE.md) for names and marks.

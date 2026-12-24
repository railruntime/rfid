# SPDX-License-Identifier: GPL-3.0-only
"""Generate one simulated RFID checkpoint passage for offline import."""
import argparse
from datetime import datetime, timezone
import json
import re
import uuid


def passage(reader, checkpoint, tags, missed=(), repeats=1):
    for value in (reader, checkpoint):
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", value):
            raise ValueError("Use a lowercase reader and checkpoint ID of up to 48 characters")
    if not 1 <= repeats <= 128 or len(tags) > 128:
        raise ValueError("Use at most 128 input tags and 1–128 reads per tag")
    if any(i < 1 or i > len(tags) for i in missed):
        raise ValueError("Missed positions start at 1 and must exist in the input")
    reads = []
    for index, tag in enumerate(tags, 1):
        if not re.fullmatch(r"(?:[0-9A-Fa-f]{2}){1,32}", tag):
            raise ValueError("Each tag must be 1–32 hexadecimal bytes")
        if index not in missed:
            reads.extend([tag.upper()] * repeats)
    if len(reads) > 128:
        raise ValueError("A passage can contain at most 128 reads")
    return {
        "format": "railruntime.rfid.sim.v1",
        "passageId": str(uuid.uuid4()),
        "observedAt": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "reader": reader,
        "checkpoint": checkpoint,
        "reads": reads,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--miss", action="append", type=int, default=[], help="omit a one-based position, repeatable")
    parser.add_argument("--repeat", type=int, default=1, help="reads per visible tag")
    parser.add_argument("tags", nargs="*")
    args = parser.parse_args()
    try:
        data = passage(args.reader, args.checkpoint, args.tags, args.miss, args.repeat)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()

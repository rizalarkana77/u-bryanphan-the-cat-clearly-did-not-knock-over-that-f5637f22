#!/usr/bin/env python3
"""Entry for the make.fun bounty "The Cat Clearly Did Not Knock Over That Mug".

The program writes one square picture to the harness output directory:
an orange tabby sitting calmly beside a freshly knocked-over red coffee
mug, coffee spilled across the table and dripping off the edge, wearing
its most convincing innocent face while one paw is still wet with coffee.

The picture ships next to this script as entry.png. Before copying it
out, the script validates the PNG signature, the IHDR dimensions
(1024x1024) and the 1 MiB size cap required by the gate, so a corrupt
or oversized asset fails loudly instead of silently scoring zero.
"""

import os
import shutil
import struct
import sys
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # 1 MiB gate cap


def read_png_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from the PNG IHDR chunk."""
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("asset is not a PNG file")
    ihdr_length = struct.unpack(">I", data[8:12])[0]
    ihdr_type = data[12:16]
    if ihdr_type != b"IHDR" or ihdr_length < 13:
        raise ValueError("PNG is missing a valid IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def validate_entry(asset: Path) -> bytes:
    """Check the bundled picture against every gate rule."""
    data = asset.read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes, over the 1 MiB cap")
    width, height = read_png_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"entry.png is {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    return data


def output_directory() -> Path:
    """Where the harness expects entry.png (env override, else /output)."""
    configured = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    return Path(configured) if configured else Path("/output")


def find_asset() -> Path | None:
    """Locate the bundled picture next to the script or in the cwd.

    The sandbox runs the entrypoint from the repo root, but a judge may
    invoke it from elsewhere, so check both anchors before giving up.
    """
    candidates = [
        Path(__file__).resolve().parent / "entry.png",
        Path.cwd() / "entry.png",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def main() -> int:
    asset = find_asset()
    if asset is None:
        print("missing bundled asset: entry.png", file=sys.stderr)
        return 1

    try:
        data = validate_entry(asset)
    except ValueError as error:
        print(f"gate validation failed: {error}", file=sys.stderr)
        return 1

    destination_dir = output_directory()
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / "entry.png"
    if destination.resolve() != asset.resolve():
        shutil.copyfile(asset, destination)

    print(
        f"wrote {destination} ({len(data)} bytes, "
        f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}) - the cat did nothing"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

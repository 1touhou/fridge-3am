#!/usr/bin/env python3
"""Write the fridge-at-3am entry image to the output path.

The scene: inside a fridge at 3 a.m., a pizza slice, pickles, a block
of cheese and a yogurt cup play poker around a bottle-cap table while
a milk carton stands guard with a flashlight and a chocolate cake
pretends to be asleep on the top shelf.

The artwork ships beside this script as ``entry.png`` (exactly
1024x1024, at most 1 MiB).  This program uses only the Python 3
standard library: it validates the PNG signature, the IHDR
dimensions and the file size, copies the bytes to the output path,
then reads the result back and compares it byte-for-byte.
"""

import binascii
import os
import struct
import sys
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024  # 1 MiB


def fail(message: str) -> None:
    print(f"entry validation failed: {message}", file=sys.stderr)
    raise SystemExit(1)


def validate_png(data: bytes) -> None:
    """Check the PNG signature, IHDR dimensions and size limit."""
    if len(data) == 0:
        fail("entry.png is empty")
    if len(data) > MAX_BYTES:
        fail(f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    if len(data) < 33:
        fail("entry.png is too short to contain a PNG IHDR chunk")
    if data[:8] != PNG_SIGNATURE:
        fail("entry.png does not start with the PNG signature")
    ihdr_length = struct.unpack(">I", data[8:12])[0]
    if ihdr_length != 13:
        fail(f"first PNG chunk length is {ihdr_length}, expected 13 (IHDR)")
    if data[12:16] != b"IHDR":
        fail("first PNG chunk is not IHDR")
    width, height = struct.unpack(">II", data[16:24])
    if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
        fail(
            f"entry.png is {width}x{height}, "
            f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    # Hardening: a header that merely *claims* 1024x1024 is not enough.
    # Verify the IHDR CRC so a corrupted or hand-edited header fails
    # here instead of at the judge, require a sane bit depth / colour
    # type pair, and require the file to end with a complete IEND
    # chunk so a truncated copy can never pass as the entry.
    stored_crc = struct.unpack(">I", data[29:33])[0]
    computed_crc = binascii.crc32(data[12:29]) & 0xFFFFFFFF
    if stored_crc != computed_crc:
        fail("IHDR CRC does not match the IHDR contents")
    bit_depth, colour_type = data[24], data[25]
    if bit_depth not in (1, 2, 4, 8, 16):
        fail(f"implausible PNG bit depth: {bit_depth}")
    if colour_type not in (0, 2, 3, 4, 6):
        fail(f"implausible PNG colour type: {colour_type}")
    if data[26] != 0 or data[27] != 0 or data[28] not in (0, 1):
        fail("implausible PNG compression/filter/interlace bytes in IHDR")
    if len(data) < 12 or data[-8:-4] != b"IEND":
        fail("entry.png does not end with a complete IEND chunk")
    iend_crc = struct.unpack(">I", data[-4:])[0]
    if iend_crc != (binascii.crc32(b"IEND") & 0xFFFFFFFF):
        fail("IEND CRC does not match")


def main() -> None:
    source = Path(__file__).resolve().parent / "entry.png"
    if not source.is_file():
        fail(f"entry.png not found beside main.py: {source}")
    data = source.read_bytes()
    validate_png(data)

    output_path = Path(os.environ.get("OUTPUT", "/output/entry.png"))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(data)

    written = output_path.read_bytes()
    if len(written) != len(data):
        fail("read-back byte length does not match the entry that was written")
    if written != data:
        fail("read-back bytes do not match the entry that was written")
    # Re-run the full validation on what actually landed on disk, so
    # the output is proven good in its own right, not just equal to a
    # source that was checked before the copy.
    validate_png(written)


if __name__ == "__main__":
    main()

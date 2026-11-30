#!/usr/bin/env python3
"""Cutest Cat Picture Showdown - entry program (round 3).

The picture was drawn once, by hand in code, and ships in this repo as
entry.png. This program does NOT re-render anything: it checks that the
bundled picture is exactly the one we mean, then copies it byte-for-byte
to the grader's output directory.

Deliberately minimal on purpose: the grader runs a pinned Python image
with no third-party packages, so this script uses only the standard
library. No rendering, no image libraries, no network - validate and
copy, nothing else.

Usage: python3 main.py [--output-dir DIR]
"""

import argparse
import hashlib
import os
import shutil
import struct
import sys

EXPECTED_SIZE = 225577
EXPECTED_SHA256 = (
    "1d88d7488dc835e4f2347f18dba3ad2cf540e36837528c5e48aa91f095eb6b37"
)
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
EXPECTED_BIT_DEPTH = 8
EXPECTED_COLOR_TYPE = 2  # truecolor RGB

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(message):
    """Report a fatal problem and stop without writing any output."""
    print("error: %s" % message, file=sys.stderr)
    return 1


def bundled_image_path():
    """Absolute path of the entry.png sitting next to this script."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "entry.png")


def read_header(data):
    """Parse the PNG signature and IHDR chunk; return (width, height,
    bit_depth, color_type). Raise ValueError on anything malformed."""
    if len(data) < 33:
        raise ValueError("file too short to be a PNG (%d bytes)" % len(data))
    if data[:8] != PNG_MAGIC:
        raise ValueError("missing PNG magic bytes")
    # First chunk must be IHDR: 4-byte length, 4-byte type, 13-byte data.
    length = struct.unpack(">I", data[8:12])[0]
    chunk_type = data[12:16]
    if chunk_type != b"IHDR":
        raise ValueError("first chunk is %r, expected IHDR" % chunk_type)
    if length != 13:
        raise ValueError("IHDR length is %d, expected 13" % length)
    ihdr = data[16:29]
    width, height, bit_depth, color_type = struct.unpack(">IIBB", ihdr[:10])
    return width, height, bit_depth, color_type


def validate(data):
    """Check the bundled image against every known property of the
    picture we intend to submit. Return None on success, else a message."""
    if len(data) != EXPECTED_SIZE:
        return (
            "entry.png is %d bytes, expected exactly %d"
            % (len(data), EXPECTED_SIZE)
        )
    try:
        width, height, bit_depth, color_type = read_header(data)
    except ValueError as exc:
        return "entry.png is not a valid PNG: %s" % exc
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        return (
            "entry.png is %dx%d, expected %dx%d"
            % (width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT)
        )
    if bit_depth != EXPECTED_BIT_DEPTH:
        return "entry.png bit depth is %d, expected %d" % (
            bit_depth,
            EXPECTED_BIT_DEPTH,
        )
    if color_type != EXPECTED_COLOR_TYPE:
        return "entry.png colour type is %d, expected %d (RGB)" % (
            color_type,
            EXPECTED_COLOR_TYPE,
        )
    # A complete PNG ends with the 12-byte IEND chunk; a truncated file
    # would fail the size check anyway, but this catches a same-size
    # corruption that leaves the tail damaged.
    if data[-12:] != struct.pack(">I", 0) + b"IEND" + b"\xaeB`\x82":
        return "entry.png is missing its IEND trailer (truncated?)"
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        return "entry.png sha256 mismatch: got %s" % digest
    return None


def pick_output_dir(override):
    """Choose where the picture goes, in order of preference:
    --output-dir, then $MAKEFUN_OUTPUT_DIR, then $MAKEFUN_OUTPUT, then a
    fresh per-entry scratch directory under /tmp. Never the repo itself."""
    candidates = []
    if override:
        candidates.append(override)
    for env_name in ("MAKEFUN_OUTPUT_DIR", "MAKEFUN_OUTPUT"):
        value = os.environ.get(env_name)
        if value:
            candidates.append(value)
    for candidate in candidates:
        if not candidate:
            continue
        try:
            os.makedirs(candidate, exist_ok=True)
            probe = os.path.join(candidate, ".write-test")
            with open(probe, "wb") as handle:
                handle.write(b"ok")
            os.remove(probe)
            return candidate
        except OSError:
            continue
    scratch = os.path.join("/tmp", "cat-showdown-%d" % os.getpid())
    os.makedirs(scratch, exist_ok=True)
    return scratch


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Copy the bundled cat picture to the output directory."
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="where to write entry.png (default: $MAKEFUN_OUTPUT_DIR, "
        "then $MAKEFUN_OUTPUT, then a scratch dir under /tmp)",
    )
    args = parser.parse_args(argv)

    source = bundled_image_path()
    if not os.path.isfile(source):
        return fail("bundled image not found next to main.py: %s" % source)
    try:
        with open(source, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        return fail("cannot read %s: %s" % (source, exc))

    problem = validate(data)
    if problem is not None:
        return fail(problem)

    output_dir = pick_output_dir(args.output_dir)
    # The grader may mount the repo read-only; never write into it.
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.abspath(output_dir) == here:
        return fail("refusing to write into the repo directory itself")
    destination = os.path.join(output_dir, "entry.png")
    try:
        shutil.copyfile(source, destination)
    except OSError as exc:
        return fail("cannot write %s: %s" % (destination, exc))

    # Write-verify: re-read the copy from disk and confirm it is the
    # exact bytes we meant to deliver before claiming success.
    try:
        with open(destination, "rb") as handle:
            written = handle.read()
    except OSError as exc:
        return fail("cannot re-read %s: %s" % (destination, exc))
    if len(written) != EXPECTED_SIZE:
        return fail(
            "wrote %d bytes to %s, expected %d"
            % (len(written), destination, EXPECTED_SIZE)
        )
    if hashlib.sha256(written).hexdigest() != EXPECTED_SHA256:
        return fail("written copy of %s failed its sha256 check" % destination)

    print(
        "wrote %s (%d bytes, sha256 %s)"
        % (destination, len(data), EXPECTED_SHA256)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

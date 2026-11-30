#!/usr/bin/env python3
"""Cat Hotel Review: One Line, No Mercy.

A cat leaves a one-line hotel-style review of its human: the bed already
belongs to the cat, and room service loses a star for waking the cat at dawn
to refill a bowl that was still half full. Running this program writes that
single review line to /output/entry.txt.
"""
import argparse
import hashlib
import sys
import tempfile
from pathlib import Path

# The review, exactly as submitted: one line, 136 characters.
REVIEW = "Five stars for the bed, which I own now. One star for room service: the human woke me at dawn to refill a bowl that was still half full."

# Where the graded entry goes, and the competition's character limit.
OUTPUT = Path("/output/entry.txt")
LIMIT = 159


def review() -> str:
    """Return the review line, exactly as it is written to the file."""
    return REVIEW


def problems(text: str) -> list:
    """List every way `text` breaks the entry rules; empty means valid."""
    found = []
    if not text.strip():
        found.append("entry is blank")
    if not 1 <= len(text) <= LIMIT:
        found.append("length %d outside 1..%d" % (len(text), LIMIT))
    if text != text.strip():
        found.append("leading or trailing whitespace")
    if "\n" in text or "\r" in text or "\t" in text:
        found.append("must be a single line with no control characters")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        found.append("control characters are not allowed")
    if any(ord(ch) in (0x200B, 0x200C, 0x200D, 0xFEFF) for ch in text):
        found.append("invisible Unicode format characters are not allowed")
    return found


def write_entry(text: str, where: Path = OUTPUT) -> Path:
    """Write `text` to the entry file, making its folder when needed."""
    where.parent.mkdir(parents=True, exist_ok=True)
    where.write_text(text, encoding="utf-8")
    return where


def summary(text: str) -> str:
    """Describe the entry: its size, its sha256, and whether it passes."""
    raw = text.encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    bad = problems(text)
    verdict = "OK" if not bad else "FAIL: " + "; ".join(bad)
    return "chars=%d bytes=%d sha256=%s gate=%s" % (
        len(text), len(raw), digest, verdict)


def self_test() -> int:
    """Check the review and the gate's edges; exit 0 only when all pass."""
    failures = []
    if problems(review()):
        failures.append("review fails its own gate: %s" % problems(review()))
    # The file must read back byte for byte as the review was written.
    with tempfile.TemporaryDirectory() as tmp:
        probe = Path(tmp) / "entry.txt"
        write_entry(review(), probe)
        if probe.read_bytes() != review().encode("utf-8"):
            failures.append("round-trip mismatch: written bytes differ")
    cases = [
        ("", False),
        ("   ", False),
        ("x" * 160, False),
        ("two\nlines", False),
        (" padded ", False),
        ("tab\there", False),
        ("bell\x07", False),
        ("zero\u200bwidth", False),
        ("\uFEFFbom", False),
        ("x", True),
        ("y" * 159, True),
    ]
    for probe_text, should_pass in cases:
        passed = not problems(probe_text)
        if passed != should_pass:
            failures.append("probe %r: expected %s, got %s" % (
                probe_text[:20], "pass" if should_pass else "fail",
                "pass" if passed else "fail"))
    if failures:
        for failure in failures:
            print("FAIL:", failure, file=sys.stderr)
        return 1
    print("self-test OK:", summary(review()))
    return 0


def main(argv=None) -> int:
    """Write the review, or run --self-test / --info instead."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true",
                        help="gate checks + boundary probes + write round-trip")
    parser.add_argument("--info", action="store_true",
                        help="print chars, bytes, sha256 and gate verdict")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.info:
        print(summary(review()))
        return 0
    bad = problems(review())
    if bad:
        print("refusing to write invalid entry:", "; ".join(bad),
              file=sys.stderr)
        return 1
    write_entry(review())
    print("wrote", OUTPUT, summary(review()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

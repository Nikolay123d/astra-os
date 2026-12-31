"""Rebuild RC12.5 from public RC12.3 and a pinned delta. Never run either installer."""
from pathlib import Path
import hashlib
import json
import re

BASE = "f8eadb51b70f4c6f11e762cf5856fc08364c84ac309cbf5bfd09592a98b7e822"
NAME = "AstraOS-1.1.1-rc12.5-Windows-x64.exe"
BLOCK = 256 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_delta(root, baseline, expected, output=None):
    """Validate all bytes in order, even during the local no-output stage check."""
    require(re.fullmatch("[a-f0-9]{64}", expected), "Expected RC12.5 SHA-256 missing")
    ranges = json.loads((root / "ranges.json").read_text("ascii"))
    require(isinstance(ranges, list) and 0 < len(ranges) <= 4096, "Unexpected number of blocks")
    h = hashlib.sha256()
    size = 0
    with baseline.open("rb") as base, (root / "updated.bin").open("rb") as diff:
        require(hashlib.file_digest(base, "sha256").hexdigest() == BASE, "RC12.3 SHA-256 mismatch")
        try:
            out = output.open("xb") if output is not None else None
            for index, (start, count) in enumerate(ranges):
                require(type(start) is int and start >= -1 and type(count) is int and 0 < count <= BLOCK,
                        "Invalid delta range")
                require(count == BLOCK or index == len(ranges)-1, "Short non-final range")
                if start == -1:
                    block = diff.read(count)
                else:
                    base.seek(start)
                    block = base.read(count)
                require(len(block) == count, "Incomplete delta block")
                if out is not None:
                    require(out.write(block) == count, "Incomplete output")
                h.update(block)
                size += count
            require(not diff.read(1), "Unexpected delta tail")
        finally:
            if output is not None and "out" in locals() and out is not None:
                out.close()
    require(h.hexdigest() == expected, "Reconstructed RC12.5 digest mismatch")
    return size


def rebuild():
    root = Path(__file__).resolve().parent
    expected = [line.split()[0] for line in (root / "files/SHA256SUMS.txt").read_text("ascii").splitlines()
                if line.endswith("  "+NAME)]
    require(len(expected) == 1, "Missing or duplicate installer digest")
    size = verify_delta(root, root / "baseline.exe", expected[0], root / "files" / NAME)
    print(NAME, size, expected[0])


if __name__ == "__main__":
    rebuild()

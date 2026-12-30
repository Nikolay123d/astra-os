"""Rebuild RC12 from the pinned public RC11 and release delta without running either EXE."""
from pathlib import Path
import hashlib
import json
import re

BASE = "b56fc5090b786b9b9a96d6bc510c21b3bcde6747155aa371e0ce4cf1b2d4664b"
NAME = "AstraOS-1.1.1-rc12-Windows-x64.exe"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rebuild():
    root = Path(__file__).resolve().parent
    expected = [line.split()[0] for line in (root/"files/SHA256SUMS.txt").read_text("ascii").splitlines()
                if line.endswith("  "+NAME)]
    require(len(expected)==1 and re.fullmatch("[a-f0-9]{64}",expected[0]),"Missing RC12 SHA-256")
    ranges = json.loads((root/"ranges.json").read_text("ascii"))
    require(0 < len(ranges) <= 4096,"Unexpected number of blocks")
    h = hashlib.sha256()
    with (root/"baseline.exe").open("rb") as base, (root/"updated.bin").open("rb") as diff:
        require(hashlib.file_digest(base,"sha256").hexdigest()==BASE,"RC11 digest mismatch")
        with (root/"files"/NAME).open("xb") as out:
            for start, count in ranges:
                require(type(start) is int and start>=-1 and type(count) is int and 0<count<=256*1024,
                        "Invalid block")
                if start==-1:
                    block = diff.read(count)
                else:
                    base.seek(start)
                    block = base.read(count)
                require(len(block)==count and out.write(block)==count,"Incomplete block")
                h.update(block)
            require(not diff.read(1),"Unexpected delta tail")
    require(h.hexdigest()==expected[0],"RC12 digest mismatch")
    print(NAME, h.hexdigest())


if __name__=="__main__":
    rebuild()

import json,shutil,hashlib
from pathlib import Path
with open("baseline.exe","wb") as base:
    for piece in sorted(Path("parts").glob("part??")):
        with piece.open("rb") as part:shutil.copyfileobj(part,base)
with open("baseline.exe","rb") as base,open("updated.bin","rb") as diff,open("files/AstraOS-1.1.1-rc1-Windows-x64.exe","wb") as out:
    assert hashlib.file_digest(base,"sha256").hexdigest()=="fa1f87a0ff4783e3225c16c765d5719784832fb1e945240e2d88d64137dffdcc"
    for start,length in json.loads(Path("ranges.json").read_text("ascii")):
        if start<0:block=diff.read(length)
        else:
            base.seek(start)
            block=base.read(length)
        assert len(block)==length
        out.write(block)
    assert not diff.read(1)